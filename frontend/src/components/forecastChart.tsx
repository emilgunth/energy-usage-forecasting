"use client"

import { Bar, CartesianGrid, ComposedChart, XAxis, YAxis } from "recharts"

import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart"
import { ToggleGroup, ToggleGroupItem } from "./ui/toggle-group"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./ui/select"
import { useState } from "react"
import { Skeleton } from "./ui/skeleton"
import type { QuarterLoad } from "@/lib/energy-api"

const chartConfig = {
  "00": {
    label: "00-15",
    color: "var(--chart-2)",
  },
  "15": {
    label: "15-30",
    color: "var(--chart-3)",
  },
  "30": {
    label: "30-45",
    color: "var(--chart-4)",
  },
  "45": {
    label: "45-60",
    color: "var(--chart-5)",
  },
  line: {
    label: "Total",
    color: "var(--chart-1)",
  },
} satisfies ChartConfig


export function ForecastChart({
  forecast,
  optimised,
  weatherDescription,
}: {
  forecast?: QuarterLoad[]
  optimised?: QuarterLoad[]
  weatherDescription?: string
}) {
  const [timeRange, setTimeRange] = useState("2d")
  const hours = timeRange === "14d" ? 14 * 24 : 2 * 24

  return (
    <Card className="@container/card w-full">
      <CardHeader>
        <CardTitle>Energy Usage Forecast</CardTitle>
        <CardDescription>
          85% historical baseline plus a linear regression trained on the remaining 15%. {weatherDescription}
        </CardDescription>
        <CardAction>
          <ToggleGroup
            type="single"
            value={timeRange}
            onValueChange={(value) => value && setTimeRange(value)}
            variant="outline"
            className="hidden *:data-[slot=toggle-group-item]:!px-4 @[767px]/card:flex"
          >
            <ToggleGroupItem value="2d">Next 2 days</ToggleGroupItem>
            <ToggleGroupItem value="14d">Next 14 days</ToggleGroupItem>
          </ToggleGroup>
          <Select value={timeRange} onValueChange={setTimeRange}>
            <SelectTrigger
              className="flex w-40 **:data-[slot=select-value]:block **:data-[slot=select-value]:truncate @[767px]/card:hidden"
              size="sm"
              aria-label="Forecast horizon"
            >
              <SelectValue placeholder="Forecast horizon" />
            </SelectTrigger>
            <SelectContent className="rounded-xl">
              <SelectItem value="2d" className="rounded-lg">
                Next 2 days
              </SelectItem>
              <SelectItem value="14d" className="rounded-lg">
                Next 14 days
              </SelectItem>
            </SelectContent>
          </Select>


        </CardAction>

      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <p className="text-sm font-medium">Regression-based forecast</p>
          {!forecast ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <ChartContainer config={chartConfig} className="h-48 w-full">
              <ComposedChart accessibilityLayer data={forecast.slice(0, hours)}>
                <CartesianGrid vertical={false} />
                <XAxis
                  dataKey={(row: QuarterLoad) => `${row.Date} ${row.Hour}:00`}
                  tickLine={false}
                  tickMargin={10}
                  axisLine={false}
                  tickFormatter={(value: string) => value.slice(5, 13)}
                />
                <YAxis
                  tickLine={false}
                  axisLine={false}
                />
                <ChartTooltip
                  cursor={false}
                  content={<ChartTooltipContent />}
                />
                <Bar dataKey="00" fill="var(--color-00)" radius={8} />
                <Bar dataKey="15" fill="var(--color-15)" radius={8} />
                <Bar dataKey="30" fill="var(--color-30)" radius={8} />
                <Bar dataKey="45" fill="var(--color-45)" radius={8} />
              </ComposedChart>
            </ChartContainer>
          )}
        </div>
        <div className="flex flex-col gap-2">
          <p className="text-sm font-medium">Optimized forecast</p>
          {!optimised ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <ChartContainer config={chartConfig} className="h-48 w-full">
              <ComposedChart accessibilityLayer data={optimised.slice(0, hours)}>
                <CartesianGrid vertical={false} />
                <XAxis
                  dataKey={(row: QuarterLoad) => `${row.Date} ${row.Hour}:00`}
                  tickLine={false}
                  tickMargin={10}
                  axisLine={false}
                  tickFormatter={(value: string) => value.slice(5, 13)}
                />
                <YAxis
                  tickLine={false}
                  axisLine={false}
                />
                <ChartTooltip
                  cursor={false}
                  content={<ChartTooltipContent />}
                />
                <Bar dataKey="00" fill="var(--color-00)" radius={8} />
                <Bar dataKey="15" fill="var(--color-15)" radius={8} />
                <Bar dataKey="30" fill="var(--color-30)" radius={8} />
                <Bar dataKey="45" fill="var(--color-45)" radius={8} />
              </ComposedChart>
            </ChartContainer>
          )}
        </div>
      </CardContent>
    </Card>

  )
}
