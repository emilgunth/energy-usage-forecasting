"use client"

import * as React from "react"
import { Building, Check, ChevronsUpDown } from "lucide-react"

import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command"
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover"
import { useAppContext } from "@/lib/app-context"


const companies = [
  { label: "All companies", value: "acc" },
  { label: "Company A", value: "A" },
  { label: "Company B", value: "B" },
  { label: "Company C", value: "C" },
  { label: "Company D", value: "D" },
]

export function ComboboxDemo({ onChangeAction }: { onChangeAction?: (value: string) => void }) {
  const [open, setOpen] = React.useState(false)

  // <-- use context instead of local state
  const { company, setCompany } = useAppContext()

  const handleSelect = (currentValue: string) => {
    const newValue = currentValue
    setCompany(newValue)           // <-- update context
    onChangeAction?.(newValue)     // <-- send to parent
    setOpen(false)
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger asChild>
        <Button
          variant="outline"
          role="combobox"
          aria-expanded={open}
          className="w-[200px] justify-between"
        >
          <Building />
          {company
            ? companies.find((c) => c.value === company)?.label
            : "Select company..."}
          <ChevronsUpDown className="opacity-50" />
        </Button>
      </PopoverTrigger>
      <PopoverContent className="w-[200px] p-0">
        <Command>
          <CommandInput placeholder="Search company..." className="h-9" />
          <CommandList>
            <CommandEmpty>No company found.</CommandEmpty>
            <CommandGroup>
              {companies.map((c) => (
                <CommandItem
                  key={c.value}
                  value={c.label}
                  onSelect={() => handleSelect(c.value)}
                >
                  {c.label}
                  <Check
                    className={cn(
                      "ml-auto",
                      company === c.value ? "opacity-100" : "opacity-0"
                    )}
                  />
                </CommandItem>
              ))}
            </CommandGroup>
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  )
}
