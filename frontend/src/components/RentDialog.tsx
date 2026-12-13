import { useEffect, useState } from "react"
import { CarFrontIcon } from "lucide-react"
import { toast } from "sonner"

import {
  getQuote,
  listCustomers,
  listGarageCars,
  listGarages,
  rentCar,
  type PriceQuote,
} from "@/api"
import { Field } from "@/components/Field"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useLoad } from "@/hooks/useLoad"
import { formatMoney, today, TYPE_LABELS } from "@/lib/format"

export function RentDialog({ onRented }: { onRented: () => void }) {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <CarFrontIcon /> New rental
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <RentForm
          onDone={() => {
            setOpen(false)
            onRented()
          }}
        />
      </DialogContent>
    </Dialog>
  )
}

function RentForm({ onDone }: { onDone: () => void }) {
  const customers = useLoad(listCustomers)
  const garages = useLoad(listGarages)
  const [customerId, setCustomerId] = useState("")
  const [pickupId, setPickupId] = useState("")
  const [carId, setCarId] = useState("")
  const [returnId, setReturnId] = useState("")
  const [start, setStart] = useState(today())
  const [end, setEnd] = useState("")
  // The quote is stored with the inputs it was calculated for, so a quote for
  // old inputs is never shown after the user changes something.
  const [quoteResult, setQuoteResult] = useState<{
    key: string
    quote?: PriceQuote
    error?: string
  } | null>(null)
  const [saving, setSaving] = useState(false)
  const quoteKey = [carId, pickupId, returnId, start, end].join("|")
  const ready = Boolean(carId && pickupId && returnId && start && end)
  const current = ready && quoteResult?.key === quoteKey ? quoteResult : null
  const quote = current?.quote ?? null
  const quoteError = current?.error ?? ""

  // Step 2 only lists the available cars stored in the chosen pickup garage.
  const cars = useLoad(
    () => (pickupId ? listGarageCars(Number(pickupId), true) : Promise.resolve([])),
    [pickupId],
  )

  function choosePickup(id: string) {
    setPickupId(id)
    setCarId("")
    setReturnId(id) // default: return to the same garage
  }

  // The price preview is always calculated by the backend.
  useEffect(() => {
    if (!ready) return
    let cancelled = false
    const [car, pickup, ret, startDate, endDate] = quoteKey.split("|")
    getQuote({
      car_id: Number(car),
      pickup_garage_id: Number(pickup),
      return_garage_id: Number(ret),
      start_date: startDate,
      end_date: endDate,
    })
      .then((result) => {
        if (!cancelled) setQuoteResult({ key: quoteKey, quote: result })
      })
      .catch((error: Error) => {
        if (!cancelled) setQuoteResult({ key: quoteKey, error: error.message })
      })
    return () => {
      cancelled = true
    }
  }, [quoteKey, ready])

  async function confirm() {
    setSaving(true)
    try {
      const rental = await rentCar({
        customer_id: Number(customerId),
        car_id: Number(carId),
        pickup_garage_id: Number(pickupId),
        return_garage_id: Number(returnId),
        start_date: start,
        expected_return_date: end,
      })
      toast.success(
        `Rental #${rental.id} created: ${rental.car_plate}, ${rental.pickup_garage_name} → ${rental.return_garage_name}`,
      )
      onDone()
    } catch (error) {
      toast.error((error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid gap-4">
      <DialogHeader>
        <DialogTitle>New rental</DialogTitle>
        <DialogDescription>
          Pick up the car where it is stored; return it to any garage.
        </DialogDescription>
      </DialogHeader>

      <Field label="Customer">
        <Select value={customerId} onValueChange={setCustomerId}>
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Choose a customer" />
          </SelectTrigger>
          <SelectContent>
            {customers.data?.map((customer) => (
              <SelectItem key={customer.id} value={String(customer.id)}>
                {customer.full_name} — {customer.email}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <div className="grid grid-cols-2 gap-4">
        <Field label="1. Pickup garage">
          <Select value={pickupId} onValueChange={choosePickup}>
            <SelectTrigger className="w-full">
              <SelectValue placeholder="Where to pick up" />
            </SelectTrigger>
            <SelectContent>
              {garages.data?.map((garage) => (
                <SelectItem key={garage.id} value={String(garage.id)}>
                  {garage.name} ({garage.state})
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
        <Field
          label="2. Car"
          hint={pickupId && cars.data?.length === 0 ? "No available cars in this garage." : undefined}
        >
          <Select value={carId} onValueChange={setCarId} disabled={!pickupId}>
            <SelectTrigger className="w-full">
              <SelectValue placeholder={pickupId ? "Choose a car" : "Pick a garage first"} />
            </SelectTrigger>
            <SelectContent>
              {cars.data?.map((car) => (
                <SelectItem key={car.id} value={String(car.id)}>
                  {car.brand} {car.model} · {TYPE_LABELS[car.car_type]} ·{" "}
                  {formatMoney(car.daily_rate)}/day
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
      </div>

      <Field label="3. Return garage" hint="Returning to another garage adds a one-way fee.">
        <Select value={returnId} onValueChange={setReturnId} disabled={!pickupId}>
          <SelectTrigger className="w-full">
            <SelectValue placeholder="Same as pickup" />
          </SelectTrigger>
          <SelectContent>
            {garages.data?.map((garage) => (
              <SelectItem key={garage.id} value={String(garage.id)}>
                {garage.name} ({garage.state})
                {String(garage.id) === pickupId && " — same as pickup"}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <div className="grid grid-cols-2 gap-4">
        <Field label="4. Start date" htmlFor="r-start">
          <Input id="r-start" type="date" value={start} onChange={(e) => setStart(e.target.value)} />
        </Field>
        <Field label="Expected return date" htmlFor="r-end">
          <Input id="r-end" type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
        </Field>
      </div>

      <QuotePanel quote={quote} error={quoteError} />

      <DialogFooter>
        <Button onClick={confirm} disabled={!quote || !customerId || saving}>
          {saving ? "Renting…" : "Confirm rental"}
        </Button>
      </DialogFooter>
    </div>
  )
}

function QuotePanel({ quote, error }: { quote: PriceQuote | null; error: string }) {
  if (error) {
    return (
      <p className="rounded-md border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
        {error}
      </p>
    )
  }
  if (!quote) {
    return (
      <p className="rounded-md border border-dashed p-3 text-sm text-muted-foreground">
        Fill in the car, garages and dates to see the price.
      </p>
    )
  }
  return (
    <dl className="grid grid-cols-[1fr_auto] gap-x-6 gap-y-1 rounded-md border bg-muted/40 p-3 text-sm">
      <dt className="text-muted-foreground">
        Base price ({quote.days} day{quote.days === 1 ? "" : "s"})
      </dt>
      <dd className="text-right tabular-nums">{formatMoney(quote.base_price)}</dd>
      <dt className="text-muted-foreground">One-way fee</dt>
      <dd className="text-right tabular-nums">{formatMoney(quote.one_way_fee)}</dd>
      <dt className="font-medium">Total</dt>
      <dd className="text-right font-semibold tabular-nums">{formatMoney(quote.total)}</dd>
    </dl>
  )
}
