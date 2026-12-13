import { listRentals, type Rental } from "@/api"
import { PageHeader } from "@/components/PageHeader"
import { RentDialog } from "@/components/RentDialog"
import { ReturnDialog } from "@/components/ReturnDialog"
import { Badge } from "@/components/ui/badge"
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

export function RentalsPage() {
  const active = useLoad(() => listRentals(true))
  const closed = useLoad(() => listRentals(false))

  function reload() {
    void active.reload()
    void closed.reload()
  }

  return (
    <div className="grid gap-6">
      <PageHeader
        title="Rentals"
        description="Rent a car from its garage and return it to any garage."
        actions={<RentDialog onRented={reload} />}
      />

      <section className="grid gap-2">
        <h3 className="text-sm font-medium text-muted-foreground">
          Active ({active.data?.length ?? 0})
        </h3>
        <RentalTable rentals={active.data} loading={active.loading} empty="No car is out right now.">
          {(rental) => <ReturnDialog rental={rental} onReturned={reload} />}
        </RentalTable>
      </section>

      <section className="grid gap-2">
        <h3 className="text-sm font-medium text-muted-foreground">
          Closed ({closed.data?.length ?? 0})
        </h3>
        <RentalTable rentals={closed.data} loading={closed.loading} empty="No closed rentals yet." />
      </section>
    </div>
  )
}

function RentalTable({
  rentals,
  loading,
  empty,
  children,
}: {
  rentals: Rental[] | null
  loading: boolean
  empty: string
  children?: (rental: Rental) => React.ReactNode
}) {
  return (
    <div className="rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>#</TableHead>
            <TableHead>Customer</TableHead>
            <TableHead>Car</TableHead>
            <TableHead>Dates</TableHead>
            <TableHead>Pickup → return</TableHead>
            <TableHead className="text-right">Total</TableHead>
            {children && <TableHead />}
          </TableRow>
        </TableHeader>
        <TableBody>
          {rentals?.map((rental) => (
            <TableRow key={rental.id}>
              <TableCell className="tabular-nums">{rental.id}</TableCell>
              <TableCell>{rental.customer_name}</TableCell>
              <TableCell>
                {rental.car_label}{" "}
                <span className="font-mono text-xs text-muted-foreground">{rental.car_plate}</span>
              </TableCell>
              <TableCell className="tabular-nums">
                {rental.start_date} → {rental.actual_return_date ?? rental.expected_return_date}
              </TableCell>
              <TableCell>
                {rental.pickup_garage_name} → {rental.return_garage_name}{" "}
                {rental.is_one_way && <Badge variant="outline">one-way</Badge>}
              </TableCell>
              <TableCell className="text-right tabular-nums">
                {rental.is_active ? (
                  <span className="text-muted-foreground">open</span>
                ) : (
                  formatMoney(rental.total_cost)
                )}
              </TableCell>
              {children && <TableCell className="text-right">{children(rental)}</TableCell>}
            </TableRow>
          ))}
          {!loading && rentals?.length === 0 && (
            <TableRow>
              <TableCell colSpan={7} className="py-6 text-center text-muted-foreground">
                {empty}
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
    </div>
  )
}
