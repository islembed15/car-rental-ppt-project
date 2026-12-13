// Display helpers only: they format numbers that the API already calculated.

// Euros in German format, e.g. 1.234,56 €
const money = new Intl.NumberFormat("de-DE", { style: "currency", currency: "EUR" })

export const formatMoney = (value: number | null | undefined) =>
  value === null || value === undefined ? "—" : money.format(value)

export const TYPE_LABELS: Record<string, string> = {
  economy: "Economy",
  suv: "SUV",
  luxury: "Luxury",
}

/** Today's date as YYYY-MM-DD in the user's local time zone. */
export function today(): string {
  const now = new Date()
  const offset = now.getTimezoneOffset() * 60_000
  return new Date(now.getTime() - offset).toISOString().slice(0, 10)
}
