import { Badge } from "@/components/ui/badge"

/** "Space" / "Full" badge; the flag itself comes from the API. */
export function SpaceBadge({ hasSpace }: { hasSpace: boolean }) {
  return hasSpace ? (
    <Badge variant="secondary">Space</Badge>
  ) : (
    <Badge variant="destructive">Full</Badge>
  )
}

export function CarStatusBadge({ status }: { status: string }) {
  if (status === "available") return <Badge variant="secondary">Available</Badge>
  if (status === "rented") return <Badge>Rented</Badge>
  return <Badge variant="outline">Maintenance</Badge>
}
