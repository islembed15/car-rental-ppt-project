import { useState, type FormEvent } from "react"
import { PlusIcon } from "lucide-react"
import { toast } from "sonner"

import {
  addCar,
  CAR_TYPES,
  listGarages,
  searchCars,
  type CarFilters,
  type CarType,
  type Garage,
} from "@/api"
import { Field } from "@/components/Field"
import { PageHeader } from "@/components/PageHeader"
import { CarStatusBadge } from "@/components/StatusBadge"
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useLoad } from "@/hooks/useLoad"
import { formatMoney, TYPE_LABELS } from "@/lib/format"

const ALL = "all"

export function FleetPage() {
  const garages = useLoad(listGarages)
  const [garageId, setGarageId] = useState(ALL)
  const [state, setState] = useState(ALL)
  const [carType, setCarType] = useState(ALL)
  const [maxRate, setMaxRate] = useState("")
  const [availableOnly, setAvailableOnly] = useState(false)

  const filters: CarFilters = {
    garage_id: garageId === ALL ? undefined : Number(garageId),
    state: state === ALL ? undefined : state,
    car_type: carType === ALL ? undefined : (carType as CarType),
    max_rate: maxRate ? Number(maxRate) : undefined,
    available: availableOnly,
  }
  const cars = useLoad(() => searchCars(filters), [JSON.stringify(filters)])
  const states = [...new Set(garages.data?.map((garage) => garage.state))].sort()

  function reloadAll() {
    void cars.reload()
    void garages.reload()
  }

  return (
    <div className="grid gap-4">
      <PageHeader
        title="Fleet"
        description="Every car and the garage it is stored in right now."
        actions={<AddCarDialog garages={garages.data ?? []} onAdded={reloadAll} />}
      />

      <div className="grid gap-3 rounded-lg border bg-muted/30 p-4 sm:grid-cols-2 lg:grid-cols-5">
        <Field label="Garage">
          <Select value={garageId} onValueChange={setGarageId}>
            <SelectTrigger className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>All garages</SelectItem>
              {garages.data?.map((garage) => (
                <SelectItem key={garage.id} value={String(garage.id)}>
                  {garage.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
        <Field label="State">
          <Select value={state} onValueChange={setState}>
            <SelectTrigger className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>All states</SelectItem>
              {states.map((name) => (
                <SelectItem key={name} value={name}>
                  {name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
        <Field label="Type">
          <Select value={carType} onValueChange={setCarType}>
            <SelectTrigger className="w-full">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value={ALL}>All types</SelectItem>
              {CAR_TYPES.map((type) => (
                <SelectItem key={type} value={type}>
                  {TYPE_LABELS[type]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </Field>
        <Field label="Max daily rate (€)" htmlFor="max-rate">
          <Input
            id="max-rate"
            type="number"
            min={0}
            placeholder="Any"
            value={maxRate}
            onChange={(event) => setMaxRate(event.target.value)}
          />
        </Field>
        <label className="flex items-center gap-2 self-end pb-2 text-sm">
          <input
            type="checkbox"
            className="size-4 accent-primary"
            checked={availableOnly}
            onChange={(event) => setAvailableOnly(event.target.checked)}
          />
          Available only
        </label>
      </div>

      <div className="rounded-lg border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Plate</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Car</TableHead>
              <TableHead>Garage</TableHead>
              <TableHead className="text-right">Daily rate</TableHead>
              <TableHead className="text-right">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {cars.data?.map((car) => (
              <TableRow key={car.id}>
                <TableCell className="font-mono text-xs">{car.plate_number}</TableCell>
                <TableCell>{TYPE_LABELS[car.car_type]}</TableCell>
                <TableCell>
                  {car.brand} {car.model}{" "}
                  <span className="text-muted-foreground">{car.year}</span>
                </TableCell>
                <TableCell>{car.garage_name}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatMoney(car.daily_rate)}
                </TableCell>
                <TableCell className="text-right">
                  <CarStatusBadge status={car.status} />
                </TableCell>
              </TableRow>
            ))}
            {!cars.loading && cars.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} className="py-8 text-center text-muted-foreground">
                  No cars match these filters.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

const EMPTY_CAR = {
  car_type: "economy",
  plate_number: "",
  brand: "",
  model: "",
  year: String(new Date().getFullYear()),
  daily_rate: "",
  garage_id: "",
}

function AddCarDialog({ garages, onAdded }: { garages: Garage[]; onAdded: () => void }) {
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(EMPTY_CAR)
  const set = (key: keyof typeof form, value: string) => setForm({ ...form, [key]: value })

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!form.garage_id) {
      toast.error("Choose a garage for the car")
      return
    }
    setSaving(true)
    try {
      const car = await addCar({
        ...form,
        car_type: form.car_type as CarType,
        year: Number(form.year),
        daily_rate: Number(form.daily_rate),
        garage_id: Number(form.garage_id),
      })
      toast.success(`Car ${car.plate_number} added to ${car.garage_name}`)
      setForm(EMPTY_CAR)
      setOpen(false)
      onAdded()
    } catch (error) {
      toast.error((error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>
          <PlusIcon /> Add car
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={submit} className="grid gap-4">
          <DialogHeader>
            <DialogTitle>Add car</DialogTitle>
            <DialogDescription>The car is stored in the garage you choose.</DialogDescription>
          </DialogHeader>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Type">
              <Select value={form.car_type} onValueChange={(value) => set("car_type", value)}>
                <SelectTrigger className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {CAR_TYPES.map((type) => (
                    <SelectItem key={type} value={type}>
                      {TYPE_LABELS[type]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </Field>
            <Field label="Plate number" htmlFor="c-plate">
              <Input
                id="c-plate"
                required
                value={form.plate_number}
                onChange={(e) => set("plate_number", e.target.value)}
              />
            </Field>
            <Field label="Brand" htmlFor="c-brand">
              <Input id="c-brand" required value={form.brand} onChange={(e) => set("brand", e.target.value)} />
            </Field>
            <Field label="Model" htmlFor="c-model">
              <Input id="c-model" required value={form.model} onChange={(e) => set("model", e.target.value)} />
            </Field>
            <Field label="Year" htmlFor="c-year">
              <Input
                id="c-year"
                type="number"
                required
                value={form.year}
                onChange={(e) => set("year", e.target.value)}
              />
            </Field>
            <Field label="Daily rate (€)" htmlFor="c-rate">
              <Input
                id="c-rate"
                type="number"
                step="0.01"
                min="0.01"
                required
                value={form.daily_rate}
                onChange={(e) => set("daily_rate", e.target.value)}
              />
            </Field>
          </div>
          <Field label="Garage">
            <Select value={form.garage_id} onValueChange={(value) => set("garage_id", value)}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Choose a garage" />
              </SelectTrigger>
              <SelectContent>
                {garages.map((garage) => (
                  <SelectItem key={garage.id} value={String(garage.id)} disabled={!garage.has_space}>
                    {garage.name} ({garage.cars_stored}/{garage.capacity})
                    {!garage.has_space && " — full"}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </Field>
          <DialogFooter>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Add car"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
