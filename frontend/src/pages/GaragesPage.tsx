import { useState, type FormEvent } from "react"
import { PlusIcon } from "lucide-react"
import { toast } from "sonner"

import { addGarage, listGarages } from "@/api"
import { Field } from "@/components/Field"
import { PageHeader } from "@/components/PageHeader"
import { SpaceBadge } from "@/components/StatusBadge"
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
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { useLoad } from "@/hooks/useLoad"

export function GaragesPage() {
  const { data: garages, loading, reload } = useLoad(listGarages)

  return (
    <div className="grid gap-4">
      <PageHeader
        title="Garages"
        description="Branches where cars are stored. A car is picked up where it is stored and can be returned to any garage with space."
        actions={<AddGarageDialog onAdded={reload} />}
      />
      <div className="rounded-lg border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Location</TableHead>
              <TableHead>State</TableHead>
              <TableHead className="text-right">Cars / capacity</TableHead>
              <TableHead className="text-right">Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {garages?.map((garage) => (
              <TableRow key={garage.id}>
                <TableCell className="font-medium">{garage.name}</TableCell>
                <TableCell>{garage.location}</TableCell>
                <TableCell>{garage.state}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {garage.cars_stored} / {garage.capacity}
                </TableCell>
                <TableCell className="text-right">
                  <SpaceBadge hasSpace={garage.has_space} />
                </TableCell>
              </TableRow>
            ))}
            {!loading && garages?.length === 0 && (
              <TableRow>
                <TableCell colSpan={5} className="py-8 text-center text-muted-foreground">
                  No garages yet. Add one, or import garages.csv from the Import / Export tab.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

function AddGarageDialog({ onAdded }: { onAdded: () => void }) {
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ name: "", location: "", state: "", capacity: "" })

  const update = (key: keyof typeof form) => (event: { target: { value: string } }) =>
    setForm({ ...form, [key]: event.target.value })

  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    try {
      const garage = await addGarage({ ...form, capacity: Number(form.capacity) })
      toast.success(`Garage ${garage.name} created`)
      setForm({ name: "", location: "", state: "", capacity: "" })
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
          <PlusIcon /> Add garage
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={submit} className="grid gap-4">
          <DialogHeader>
            <DialogTitle>Add garage</DialogTitle>
            <DialogDescription>Every garage needs an address, a state and a capacity.</DialogDescription>
          </DialogHeader>
          <Field label="Name" htmlFor="g-name">
            <Input id="g-name" required value={form.name} onChange={update("name")} />
          </Field>
          <Field label="Location (address)" htmlFor="g-location">
            <Input id="g-location" required value={form.location} onChange={update("location")} />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="State / city" htmlFor="g-state">
              <Input id="g-state" required value={form.state} onChange={update("state")} />
            </Field>
            <Field label="Capacity" htmlFor="g-capacity">
              <Input
                id="g-capacity"
                type="number"
                min={1}
                required
                value={form.capacity}
                onChange={update("capacity")}
              />
            </Field>
          </div>
          <DialogFooter>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Create garage"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
