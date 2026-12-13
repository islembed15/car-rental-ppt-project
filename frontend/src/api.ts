// The only module that talks to the backend. Every price, fee and
// availability flag shown in the UI comes from these calls; the frontend never
// calculates them itself.

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000"

export type CarType = "economy" | "suv" | "luxury"
export const CAR_TYPES: CarType[] = ["economy", "suv", "luxury"]

export interface Garage {
  id: number
  name: string
  location: string
  state: string
  capacity: number
  cars_stored: number
  has_space: boolean
}
export type GarageCreate = Pick<Garage, "name" | "location" | "state" | "capacity">

export interface Car {
  id: number
  car_type: CarType
  plate_number: string
  brand: string
  model: string
  year: number
  daily_rate: number
  status: "available" | "rented" | "maintenance"
  garage_id: number
  garage_name: string | null
}
export type CarCreate = Omit<Car, "id" | "status" | "garage_name">

export interface Customer {
  id: number
  full_name: string
  email: string
  phone: string
  licence_number: string
  active_rentals: number
  total_spent: number
}
export type CustomerCreate = Pick<
  Customer,
  "full_name" | "email" | "phone" | "licence_number"
>

export interface Rental {
  id: number
  car_id: number
  car_plate: string
  car_label: string
  customer_id: number
  customer_name: string
  start_date: string
  expected_return_date: string
  actual_return_date: string | null
  pickup_garage_id: number
  pickup_garage_name: string
  return_garage_id: number
  return_garage_name: string
  is_active: boolean
  is_one_way: boolean
  base_price: number
  late_fee: number
  one_way_fee: number
  total_cost: number | null
}

export interface RentalCreate {
  customer_id: number
  car_id: number
  pickup_garage_id: number
  return_garage_id: number
  start_date: string
  expected_return_date: string
}

export interface PriceQuote {
  days: number
  base_price: number
  one_way_fee: number
  total: number
}

export interface Report {
  total_revenue: number
  total_rentals: number
  active_rentals_count: number
  most_rented_car: string | null
  cars_per_garage: Record<string, number>
  one_way_rentals_count: number
  one_way_revenue: number
  most_popular_pickup_garage: string | null
  most_popular_return_garage: string | null
}

export interface ImportResult {
  imported: number
  rejected: { row: number; reason: string }[]
}

export interface CarFilters {
  garage_id?: number
  state?: string
  car_type?: CarType
  max_rate?: number
  available?: boolean
}

/** Error thrown for any non-OK response; `message` is the backend's detail. */
export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function query(params: object): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value))
    }
  }
  const text = search.toString()
  return text ? `?${text}` : ""
}

/** Turn FastAPI's error bodies into one readable message. */
function errorMessage(body: unknown, fallback: string): string {
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail
    if (typeof detail === "string") return detail
    // 422 validation errors: a list of {loc, msg}
    if (Array.isArray(detail)) {
      return detail
        .map((item: { loc?: unknown[]; msg?: string }) => {
          const field = item.loc?.slice(1).join(".")
          return field ? `${field}: ${item.msg}` : item.msg
        })
        .join("; ")
    }
  }
  return fallback
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, init)
  } catch {
    throw new ApiError(0, `Cannot reach the API at ${API_URL}. Is the backend running?`)
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(
      response.status,
      errorMessage(body, `${response.status} ${response.statusText}`),
    )
  }
  return (await response.json()) as T
}

function post<T>(path: string, body: unknown): Promise<T> {
  return request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
}

// ---- garages
export const listGarages = () => request<Garage[]>("/garages")
export const getGarage = (id: number) => request<Garage>(`/garages/${id}`)
export const addGarage = (data: GarageCreate) => post<Garage>("/garages", data)
export const listGarageCars = (id: number, available = false) =>
  request<Car[]>(`/garages/${id}/cars${query({ available })}`)

// ---- cars
export const searchCars = (filters: CarFilters = {}) =>
  request<Car[]>(`/cars${query(filters)}`)
export const addCar = (data: CarCreate) => post<Car>("/cars", data)

// ---- customers
export const listCustomers = () => request<Customer[]>("/customers")
export const addCustomer = (data: CustomerCreate) =>
  post<Customer>("/customers", data)

// ---- rentals
export const listRentals = (active?: boolean) =>
  request<Rental[]>(`/rentals${query({ active })}`)
export const getQuote = (params: {
  car_id: number
  pickup_garage_id: number
  return_garage_id: number
  start_date: string
  end_date: string
}) => request<PriceQuote>(`/rentals/quote${query(params)}`)
export const rentCar = (data: RentalCreate) => post<Rental>("/rentals", data)
export interface ReturnOption extends Garage {
  can_accept: boolean
  is_planned: boolean
  one_way_fee: number
}
export const getReturnOptions = (id: number) =>
  request<ReturnOption[]>(`/rentals/${id}/return-options`)
export const returnCar = (
  id: number,
  data: { return_date: string; return_garage_id?: number | null },
) => post<Rental>(`/rentals/${id}/return`, data)

// ---- reports
export const getReport = () => request<Report>("/reports")

// ---- CSV
export type ExportKind = "fleet" | "rentals" | "garages" | "customers"
export type ImportKind = "fleet" | "garages" | "customers"

export const exportUrl = (kind: ExportKind) => `${API_URL}/export/${kind}`

export function importCsv(kind: ImportKind, file: File): Promise<ImportResult> {
  const form = new FormData()
  form.append("file", file)
  return request<ImportResult>(`/import/${kind}`, { method: "POST", body: form })
}
