"use client"

import { Bar, CartesianGrid, ComposedChart, Line, XAxis, YAxis } from "recharts"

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
import type { HourlyLoad, QuarterLoad } from "@/lib/energy-api"

const chartConfig1 = {
  value: {
    label: "KW",
    color: "var(--chart-1)",
  },
  line: {
    label: "Physical Power Limit",
    color: "var(--chart-2)",
  },
} satisfies ChartConfig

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
    label: "Physical Power Limit",
    color: "var(--chart-2)",
  },
} satisfies ChartConfig


export function CustomChartBar({
  data24,
  data48,
  dataLine24,
  dataLine48,
  dataq24,
  dataq48,
  dataqLine24,
  dataqLine48,
}: {
  data24: HourlyLoad[]
  data48: HourlyLoad[]
  dataLine24: HourlyLoad[]
  dataLine48: HourlyLoad[]
  dataq24: QuarterLoad[]
  dataq48: QuarterLoad[]
  dataqLine24?: QuarterLoad[]
  dataqLine48?: QuarterLoad[]
}) {
  const [timeRange, setTimeRange] = useState("24h")

  const lineData =
    (timeRange == "48h" ? dataLine48 : dataLine24)?.map((d) => ({
      ...d,
      kWLine: 325,
    })) ?? []

  const quarterLineData =
    (timeRange == "48h" ? dataqLine48 : dataqLine24)?.map((d) => ({
      ...d,
      quarterLine: d["00"] + d["15"] + d["30"] + d["45"],
    })) ?? []

  return (
    <Card className="@container/card w-full">
      <CardHeader>
        <CardTitle>Historical Load Profile</CardTitle>
        <CardDescription>Hour to 15 minutes</CardDescription>
        <CardAction>
          <ToggleGroup
            type="single"
            value={timeRange}
            onValueChange={setTimeRange}
            variant="outline"
            className="hidden *:data-[slot=toggle-group-item]:!px-4 @[767px]/card:flex"
          >
            <ToggleGroupItem value="24h">Last 24 hours</ToggleGroupItem>
            <ToggleGroupItem value="48h">Last 48 hours</ToggleGroupItem>
          </ToggleGroup>
          <Select value={timeRange} onValueChange={setTimeRange}>
            <SelectTrigger
              className="flex w-40 **:data-[slot=select-value]:block **:data-[slot=select-value]:truncate @[767px]/card:hidden"
              size="sm"
              aria-label="Select a value"
            >
              <SelectValue placeholder="Last 3 months" />
            </SelectTrigger>
            <SelectContent className="rounded-xl">
              <SelectItem value="24h" className="rounded-lg">
                Last 24 hours
              </SelectItem>
              <SelectItem value="48h" className="rounded-lg">
                Last 48 hours
              </SelectItem>
            </SelectContent>
          </Select>


        </CardAction>

      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <ChartContainer config={chartConfig1} className="h-48 w-full">
          <ComposedChart accessibilityLayer data={timeRange == "48h" ? data48 : data24}>
            <CartesianGrid vertical={false} />
            <XAxis
              dataKey="Hour"
              tickLine={false}
              tickMargin={10}
              axisLine={false}
              tickFormatter={(value) => value.slice(0, 3)}
            />
            <YAxis
              dataKey="kW"
              tickLine={false}
              axisLine={false}
            />
            <ChartTooltip
              cursor={false}
              content={<ChartTooltipContent hideLabel />}
            />
            <Bar dataKey="kW" fill="var(--color-value)" radius={8} />
            <Line
              type="stepAfter"
              dataKey="kWLine"
              data={lineData}
              stroke="var(--color-line)"
              strokeWidth={2}
              dot={false}
              connectNulls
            />
          </ComposedChart>
        </ChartContainer>
        <ChartContainer config={chartConfig} className="h-48 w-full">
          <ComposedChart accessibilityLayer data={timeRange == "48h" ? dataq48 : dataq24}>
            <CartesianGrid vertical={false} />
            <XAxis
              dataKey="Hour"
              tickLine={false}
              tickMargin={10}
              axisLine={false}
              tickFormatter={(value) => value.slice(0, 3)}
            />
            <YAxis
              dataKey="00"
              tickLine={false}
              axisLine={false}
            />
            <ChartTooltip
              cursor={false}
              content={<ChartTooltipContent hideLabel />}
            />
            <Bar dataKey="00" fill="var(--color-00)" radius={8} />
            <Bar dataKey="15" fill="var(--color-15)" radius={8} />
            <Bar dataKey="30" fill="var(--color-30)" radius={8} />
            <Bar dataKey="45" fill="var(--color-45)" radius={8} />
            <Line
              type="stepAfter"
              dataKey="quarterLine"
              data={quarterLineData}
              stroke="var(--color-line)"
              strokeWidth={2}
              dot={false}
              connectNulls
            />
          </ComposedChart>
        </ChartContainer>
      </CardContent>
    </Card>

  )
}
