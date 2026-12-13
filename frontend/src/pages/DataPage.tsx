import { useState } from "react"
import { DownloadIcon, UploadIcon } from "lucide-react"
import { toast } from "sonner"

import { exportUrl, importCsv, type ExportKind, type ImportKind, type ImportResult } from "@/api"
import { Field } from "@/components/Field"
import { PageHeader } from "@/components/PageHeader"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"

const EXPORTS: ExportKind[] = ["garages", "fleet", "customers", "rentals"]
const IMPORTS: { kind: ImportKind; label: string }[] = [
  { kind: "garages", label: "Garages (garages.csv)" },
  { kind: "fleet", label: "Cars (cars.csv)" },
  { kind: "customers", label: "Customers (customers.csv)" },
]

export function DataPage() {
  const [kind, setKind] = useState<ImportKind>("garages")
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<ImportResult | null>(null)
  const [uploading, setUploading] = useState(false)

  async function upload() {
    if (!file) return
    setUploading(true)
    setResult(null)
    try {
      const outcome = await importCsv(kind, file)
      setResult(outcome)
      toast.success(`${outcome.imported} row(s) imported, ${outcome.rejected.length} rejected`)
    } catch (error) {
      toast.error((error as Error).message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="grid gap-4">
      <PageHeader title="Import / Export" description="Move data in and out as CSV files." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Export</CardTitle>
            <CardDescription>Download the current data as CSV.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {EXPORTS.map((name) => (
              <Button key={name} variant="outline" asChild>
                <a href={exportUrl(name)} download={`${name}.csv`}>
                  <DownloadIcon /> {name}.csv
                </a>
              </Button>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Import</CardTitle>
            <CardDescription>Import garages before cars: each car row names its garage.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Data type">
                <Select value={kind} onValueChange={(value) => setKind(value as ImportKind)}>
                  <SelectTrigger className="w-full">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {IMPORTS.map((item) => (
                      <SelectItem key={item.kind} value={item.kind}>
                        {item.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </Field>
              <Field label="CSV file" htmlFor="csv-file">
                <Input
                  id="csv-file"
                  type="file"
                  accept=".csv,text/csv"
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                />
              </Field>
            </div>
            <Button onClick={upload} disabled={!file || uploading} className="justify-self-start">
              <UploadIcon /> {uploading ? "Importing…" : "Import"}
            </Button>
            {result && (
              <div className="grid gap-2 rounded-md border bg-muted/40 p-3 text-sm">
                <p>
                  <span className="font-medium">{result.imported}</span> row(s) imported,{" "}
                  <span className="font-medium">{result.rejected.length}</span> rejected.
                </p>
                {result.rejected.length > 0 && (
                  <ul className="grid gap-1 text-destructive">
                    {result.rejected.map((item) => (
                      <li key={item.row}>
                        Row {item.row}: {item.reason}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
