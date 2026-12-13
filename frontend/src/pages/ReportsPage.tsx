import { getReport, listGarages } from "@/api"
import { PageHeader } from "@/components/PageHeader"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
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

export function ReportsPage() {
  const report = useLoad(getReport)
  const garages = useLoad(listGarages)
  const r = report.data

  const stats: [string, string, string?][] = r
    ? [
        ["Total revenue", formatMoney(r.total_revenue), `${r.total_rentals} rentals in total`],
        ["Active rentals", String(r.active_rentals_count), "cars currently out"],
        ["One-way rentals", String(r.one_way_rentals_count), `${formatMoney(r.one_way_revenue)} in one-way fees`],
        ["Most rented car", r.most_rented_car ?? "—"],
        ["Top pickup garage", r.most_popular_pickup_garage ?? "—"],
        ["Top return garage", r.most_popular_return_garage ?? "—"],
      ]
    : []

  return (
    <div className="grid gap-4">
      <PageHeader title="Reports" description="Revenue, rentals and garage statistics, calculated by the backend." />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {stats.map(([label, value, note]) => (
          <Card key={label} size="sm">
            <CardHeader>
              <CardDescription>{label}</CardDescription>
              <CardTitle className="text-xl tabular-nums">{value}</CardTitle>
            </CardHeader>
            {note && <CardContent className="text-xs text-muted-foreground">{note}</CardContent>}
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Cars per garage</CardTitle>
          <CardDescription>Where the fleet is stored right now (rented cars count in their pickup garage).</CardDescription>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Garage</TableHead>
                <TableHead>State</TableHead>
                <TableHead className="text-right">Cars</TableHead>
                <TableHead className="text-right">Capacity</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {r &&
                Object.entries(r.cars_per_garage).map(([name, count]) => {
                  const garage = garages.data?.find((g) => g.name === name)
                  return (
                    <TableRow key={name}>
                      <TableCell className="font-medium">{name}</TableCell>
                      <TableCell>{garage?.state}</TableCell>
                      <TableCell className="text-right tabular-nums">{count}</TableCell>
                      <TableCell className="text-right tabular-nums">{garage?.capacity}</TableCell>
                    </TableRow>
                  )
                })}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  )
}
