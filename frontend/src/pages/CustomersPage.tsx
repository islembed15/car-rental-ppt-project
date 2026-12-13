import { useState, type FormEvent } from "react"
import { UserPlusIcon } from "lucide-react"
import { toast } from "sonner"

import { addCustomer, listCustomers } from "@/api"
import { Field } from "@/components/Field"
import { PageHeader } from "@/components/PageHeader"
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
import { formatMoney } from "@/lib/format"

export function CustomersPage() {
  const { data: customers, loading, reload } = useLoad(listCustomers)

  return (
    <div className="grid gap-4">
      <PageHeader
        title="Customers"
        description="Registered clients. Email and licence number must be unique."
        actions={<RegisterDialog onAdded={reload} />}
      />
      <div className="rounded-lg border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Email</TableHead>
              <TableHead>Phone</TableHead>
              <TableHead>Licence</TableHead>
              <TableHead className="text-right">Active rentals</TableHead>
              <TableHead className="text-right">Total spent</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {customers?.map((customer) => (
              <TableRow key={customer.id}>
                <TableCell className="font-medium">{customer.full_name}</TableCell>
                <TableCell>{customer.email}</TableCell>
                <TableCell>{customer.phone}</TableCell>
                <TableCell className="font-mono text-xs">{customer.licence_number}</TableCell>
                <TableCell className="text-right tabular-nums">{customer.active_rentals}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {formatMoney(customer.total_spent)}
                </TableCell>
              </TableRow>
            ))}
            {!loading && customers?.length === 0 && (
              <TableRow>
                <TableCell colSpan={6} className="py-8 text-center text-muted-foreground">
                  No customers yet.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>
    </div>
  )
}

const EMPTY = { full_name: "", email: "", phone: "", licence_number: "" }

function RegisterDialog({ onAdded }: { onAdded: () => void }) {
  const [open, setOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(EMPTY)
  const set = (key: keyof typeof EMPTY) => (event: { target: { value: string } }) =>
    setForm({ ...form, [key]: event.target.value })

  async function submit(event: FormEvent) {
    event.preventDefault()
    setSaving(true)
    try {
      const customer = await addCustomer(form)
      toast.success(`${customer.full_name} registered`)
      setForm(EMPTY)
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
          <UserPlusIcon /> Register customer
        </Button>
      </DialogTrigger>
      <DialogContent>
        <form onSubmit={submit} className="grid gap-4">
          <DialogHeader>
            <DialogTitle>Register customer</DialogTitle>
            <DialogDescription>All fields are required.</DialogDescription>
          </DialogHeader>
          <Field label="Full name" htmlFor="cu-name">
            <Input id="cu-name" required value={form.full_name} onChange={set("full_name")} />
          </Field>
          <Field label="Email" htmlFor="cu-email">
            <Input id="cu-email" type="email" required value={form.email} onChange={set("email")} />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Phone" htmlFor="cu-phone">
              <Input id="cu-phone" required value={form.phone} onChange={set("phone")} />
            </Field>
            <Field label="Licence number" htmlFor="cu-licence">
              <Input
                id="cu-licence"
                required
                value={form.licence_number}
                onChange={set("licence_number")}
              />
            </Field>
          </div>
          <DialogFooter>
            <Button type="submit" disabled={saving}>
              {saving ? "Saving…" : "Register"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
