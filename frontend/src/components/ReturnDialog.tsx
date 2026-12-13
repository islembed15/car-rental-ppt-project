import { useState } from "react"
import { toast } from "sonner"

import { getReturnOptions, returnCar, type Rental } from "@/api"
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
import { formatMoney, today } from "@/lib/format"

export function ReturnDialog({ rental, onReturned }: { rental: Rental; onReturned: () => void }) {
  const [open, setOpen] = useState(false)
  const [receipt, setReceipt] = useState<Rental | null>(null)

  function changeOpen(next: boolean) {
    setOpen(next)
    // Refresh the lists once the receipt has been read and closed.
    if (!next && receipt) {
      setReceipt(null)
      onReturned()
    }
  }

  return (
    <Dialog open={open} onOpenChange={changeOpen}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline">
          Return
        </Button>
      </DialogTrigger>
      <DialogContent>
        {receipt ? (
          <Receipt rental={receipt} onClose={() => changeOpen(false)} />
        ) : (
          <ReturnForm rental={rental} onReturned={setReceipt} />
        )}
      </DialogContent>
    </Dialog>
  )
}

function ReturnForm({ rental, onReturned }: { rental: Rental; onReturned: (r: Rental) => void }) {
  // Which garages can take the car back is decided by the backend.
  const options = useLoad(() => getReturnOptions(rental.id), [rental.id])
  const [returnId, setReturnId] = useState(String(rental.return_garage_id))
  const [returnDate, setReturnDate] = useState(today())
  const [saving, setSaving] = useState(false)

  async function submit() {
    setSaving(true)
    try {
      const changed = Number(returnId) !== rental.return_garage_id
      const closed = await returnCar(rental.id, {
        return_date: returnDate,
        // null = keep the garage chosen when renting
        return_garage_id: changed ? Number(returnId) : null,
      })
      toast.success(`Rental #${closed.id} closed, ${closed.car_plate} is now at ${closed.return_garage_name}`)
      onReturned(closed)
    } catch (error) {
      toast.error((error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="grid gap-4">
      <DialogHeader>
        <DialogTitle>Return rental #{rental.id}</DialogTitle>
        <DialogDescription>
          {rental.car_label} ({rental.car_plate}) for {rental.customer_name}. Picked up at{" "}
          {rental.pickup_garage_name}, planned return at{" "}
          <span className="font-medium text-foreground">{rental.return_garage_name}</span>.
        </DialogDescription>
      </DialogHeader>

      <Field label="Return garage" hint="The client may change it to any garage with space.">
        <Select value={returnId} onValueChange={setReturnId}>
          <SelectTrigger className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {options.data?.map((option) => (
              <SelectItem key={option.id} value={String(option.id)} disabled={!option.can_accept}>
                {option.name} ({option.cars_stored}/{option.capacity})
                {option.is_planned && " — planned"}
                {!option.can_accept && " — full"}
                {option.can_accept && option.one_way_fee > 0 && ` — one-way fee ${formatMoney(option.one_way_fee)}`}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Return date" htmlFor="ret-date" hint={`Expected back on ${rental.expected_return_date}.`}>
        <Input id="ret-date" type="date" value={returnDate} onChange={(e) => setReturnDate(e.target.value)} />
      </Field>

      <DialogFooter>
        <Button onClick={submit} disabled={saving || !returnDate}>
          {saving ? "Returning…" : "Return car"}
        </Button>
      </DialogFooter>
    </div>
  )
}

function Receipt({ rental, onClose }: { rental: Rental; onClose: () => void }) {
  const rows: [string, string][] = [
    ["Car", `${rental.car_label} (${rental.car_plate})`],
    ["Customer", rental.customer_name],
    ["Dates", `${rental.start_date} → ${rental.actual_return_date} (planned ${rental.expected_return_date})`],
    ["Route", `${rental.pickup_garage_name} → ${rental.return_garage_name}`],
  ]
  return (
    <div className="grid gap-4">
      <DialogHeader>
        <DialogTitle>Receipt — rental #{rental.id}</DialogTitle>
        <DialogDescription>The car is now stored at {rental.return_garage_name}.</DialogDescription>
      </DialogHeader>
      <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="contents">
            <dt className="text-muted-foreground">{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
      <dl className="grid grid-cols-[1fr_auto] gap-x-6 gap-y-1 rounded-md border bg-muted/40 p-3 text-sm">
        <dt className="text-muted-foreground">Base price</dt>
        <dd className="text-right tabular-nums">{formatMoney(rental.base_price)}</dd>
        <dt className="text-muted-foreground">Late fee</dt>
        <dd className="text-right tabular-nums">{formatMoney(rental.late_fee)}</dd>
        <dt className="text-muted-foreground">One-way fee</dt>
        <dd className="text-right tabular-nums">{formatMoney(rental.one_way_fee)}</dd>
        <dt className="font-medium">Total</dt>
        <dd className="text-right font-semibold tabular-nums">{formatMoney(rental.total_cost)}</dd>
      </dl>
      <DialogFooter>
        <Button onClick={onClose}>Done</Button>
      </DialogFooter>
    </div>
  )
}
