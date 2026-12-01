"use client"

import type { QuarterLoad } from "@/lib/energy-api"
import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"

import {
  ChartConfig,
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
} from "@/components/ui/chart"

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
} satisfies ChartConfig


export function CustomChartBar1({ data }: { data: QuarterLoad[] }) {
  return (
    <ChartContainer config={chartConfig} className="h-48 w-full">
      <BarChart accessibilityLayer data={data}>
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
      </BarChart>
    </ChartContainer>

  )
}
