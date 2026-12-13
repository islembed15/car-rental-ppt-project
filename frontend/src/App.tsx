import { CarFrontIcon } from "lucide-react"

import { Toaster } from "@/components/ui/sonner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { CustomersPage } from "@/pages/CustomersPage"
import { DataPage } from "@/pages/DataPage"
import { FleetPage } from "@/pages/FleetPage"
import { GaragesPage } from "@/pages/GaragesPage"
import { RentalsPage } from "@/pages/RentalsPage"
import { ReportsPage } from "@/pages/ReportsPage"

const PAGES = [
  { value: "rentals", label: "Rentals", page: <RentalsPage /> },
  { value: "fleet", label: "Fleet", page: <FleetPage /> },
  { value: "garages", label: "Garages", page: <GaragesPage /> },
  { value: "customers", label: "Customers", page: <CustomersPage /> },
  { value: "reports", label: "Reports", page: <ReportsPage /> },
  { value: "data", label: "Import / Export", page: <DataPage /> },
]

export default function App() {
  return (
    <div className="min-h-svh bg-background">
      <header className="border-b">
        <div className="mx-auto flex max-w-6xl items-center gap-3 px-6 py-4">
          <div className="flex size-9 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <CarFrontIcon className="size-5" />
          </div>
          <div>
            <h1 className="font-semibold leading-tight">QuickRent</h1>
            <p className="text-xs text-muted-foreground">Pick up at the car's garage, return at any garage</p>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-6 py-6">
        {/* Inactive tabs are unmounted, so each page reloads fresh data when opened. */}
        <Tabs defaultValue="rentals" className="gap-6">
          <TabsList>
            {PAGES.map((page) => (
              <TabsTrigger key={page.value} value={page.value}>
                {page.label}
              </TabsTrigger>
            ))}
          </TabsList>
          {PAGES.map((page) => (
            <TabsContent key={page.value} value={page.value}>
              {page.page}
            </TabsContent>
          ))}
        </Tabs>
      </main>
      <Toaster richColors position="top-right" />
    </div>
  )
}
