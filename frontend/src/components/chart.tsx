
"use client"

import * as React from "react"
import { Area, AreaChart, CartesianGrid, XAxis } from "recharts"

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  ToggleGroup,
  ToggleGroupItem,
} from "@/components/ui/toggle-group"

export const description = "An interactive area chart"

const chartData = [
  { date: "2024-04-01", current: 222, target: 150 },
  { date: "2024-04-02", current: 97, target: 180 },
  { date: "2024-04-03", current: 167, target: 120 },
  { date: "2024-04-04", current: 242, target: 260 },
  { date: "2024-04-05", current: 373, target: 290 },
  { date: "2024-04-06", current: 301, target: 340 },
  { date: "2024-04-07", current: 245, target: 180 },
  { date: "2024-04-08", current: 409, target: 320 },
  { date: "2024-04-09", current: 59, target: 110 },
  { date: "2024-04-10", current: 261, target: 190 },
  { date: "2024-04-11", current: 327, target: 350 },
  { date: "2024-04-12", current: 292, target: 210 },
  { date: "2024-04-13", current: 342, target: 380 },
  { date: "2024-04-14", current: 137, target: 220 },
  { date: "2024-04-15", current: 120, target: 170 },
  { date: "2024-04-16", current: 138, target: 190 },
  { date: "2024-04-17", current: 446, target: 360 },
  { date: "2024-04-18", current: 364, target: 410 },
  { date: "2024-04-19", current: 243, target: 180 },
  { date: "2024-04-20", current: 89, target: 150 },
  { date: "2024-04-21", current: 137, target: 200 },
  { date: "2024-04-22", current: 224, target: 170 },
  { date: "2024-04-23", current: 138, target: 230 },
  { date: "2024-04-24", current: 387, target: 290 },
  { date: "2024-04-25", current: 215, target: 250 },
  { date: "2024-04-26", current: 75, target: 130 },
  { date: "2024-04-27", current: 383, target: 420 },
  { date: "2024-04-28", current: 122, target: 180 },
  { date: "2024-04-29", current: 315, target: 240 },
  { date: "2024-04-30", current: 454, target: 380 },
  { date: "2024-05-01", current: 165, target: 220 },
  { date: "2024-05-02", current: 293, target: 310 },
  { date: "2024-05-03", current: 247, target: 190 },
  { date: "2024-05-04", current: 385, target: 420 },
  { date: "2024-05-05", current: 481, target: 390 },
  { date: "2024-05-06", current: 498, target: 520 },
  { date: "2024-05-07", current: 388, target: 300 },
  { date: "2024-05-08", current: 149, target: 210 },
  { date: "2024-05-09", current: 227, target: 180 },
  { date: "2024-05-10", current: 293, target: 330 },
  { date: "2024-05-11", current: 335, target: 270 },
  { date: "2024-05-12", current: 197, target: 240 },
  { date: "2024-05-13", current: 197, target: 160 },
  { date: "2024-05-14", current: 448, target: 490 },
  { date: "2024-05-15", current: 473, target: 380 },
  { date: "2024-05-16", current: 338, target: 400 },
  { date: "2024-05-17", current: 499, target: 420 },
  { date: "2024-05-18", current: 315, target: 350 },
  { date: "2024-05-19", current: 235, target: 180 },
  { date: "2024-05-20", current: 177, target: 230 },
  { date: "2024-05-21", current: 82, target: 140 },
  { date: "2024-05-22", current: 81, target: 120 },
  { date: "2024-05-23", current: 252, target: 290 },
  { date: "2024-05-24", current: 294, target: 220 },
  { date: "2024-05-25", current: 201, target: 250 },
  { date: "2024-05-26", current: 213, target: 170 },
  { date: "2024-05-27", current: 420, target: 460 },
  { date: "2024-05-28", current: 233, target: 190 },
  { date: "2024-05-29", current: 78, target: 130 },
  { date: "2024-05-30", current: 340, target: 280 },
  { date: "2024-05-31", current: 178, target: 230 },
  { date: "2024-06-01", current: 178, target: 200 },
  { date: "2024-06-02", current: 470, target: 410 },
  { date: "2024-06-03", current: 103, target: 160 },
  { date: "2024-06-04", current: 439, target: 380 },
  { date: "2024-06-05", current: 88, target: 140 },
  { date: "2024-06-06", current: 294, target: 250 },
  { date: "2024-06-07", current: 323, target: 370 },
  { date: "2024-06-08", current: 385, target: 320 },
  { date: "2024-06-09", current: 438, target: 480 },
  { date: "2024-06-10", current: 155, target: 200 },
  { date: "2024-06-11", current: 92, target: 150 },
  { date: "2024-06-12", current: 492, target: 420 },
  { date: "2024-06-13", current: 81, target: 130 },
  { date: "2024-06-14", current: 426, target: 380 },
  { date: "2024-06-15", current: 307, target: 350 },
  { date: "2024-06-16", current: 371, target: 310 },
  { date: "2024-06-17", current: 475, target: 520 },
  { date: "2024-06-18", current: 107, target: 170 },
  { date: "2024-06-19", current: 341, target: 290 },
  { date: "2024-06-20", current: 408, target: 450 },
  { date: "2024-06-21", current: 169, target: 210 },
  { date: "2024-06-22", current: 317, target: 270 },
  { date: "2024-06-23", current: 480, target: 530 },
  { date: "2024-06-24", current: 132, target: 180 },
  { date: "2024-06-25", current: 141, target: 190 },
  { date: "2024-06-26", current: 434, target: 380 },
  { date: "2024-06-27", current: 448, target: 490 },
  { date: "2024-06-28", current: 149, target: 200 },
  { date: "2024-06-29", current: 103, target: 160 },
  { date: "2024-06-30", current: 446, target: 400 },
]

const chartConfig = {
  visitors: {
    label: "Visitors",
  },
  current: {
    label: "current",
    color: "var(--chart-5)",
  },
  target: {
    label: "target",
    color: "var(--chart-2)",
  },
} satisfies ChartConfig

export function ChartAreaInteractive() {
  const [timeRange, setTimeRange] = React.useState("90d")

  const filteredData = chartData.filter((item) => {
    const date = new Date(item.date)
    const referenceDate = new Date("2024-06-30")
    let daysToSubtract = 90
    if (timeRange === "30d") {
      daysToSubtract = 30
    } else if (timeRange === "7d") {
      daysToSubtract = 7
    }
    const startDate = new Date(referenceDate)
    startDate.setDate(startDate.getDate() - daysToSubtract)
    return date >= startDate
  })

  return (
    <Card className="@container/card w-full">
      <CardHeader>
        <CardTitle>Forecast Power Consumtion</CardTitle>
        <CardDescription>
          <span className="hidden @[540px]/card:block">
            Current vs Target power consumption
          </span>
          <span className="@[540px]/card:hidden">Last 3 months</span>
        </CardDescription>
        <CardAction>
          <ToggleGroup
            type="single"
            value={timeRange}
            onValueChange={setTimeRange}
            variant="outline"
            className="hidden *:data-[slot=toggle-group-item]:!px-4 @[767px]/card:flex"
          >
            <ToggleGroupItem value="90d">Next 2 days</ToggleGroupItem>
            <ToggleGroupItem value="30d">Next 14 days</ToggleGroupItem>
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
              <SelectItem value="90d" className="rounded-lg">
                Last 3 months
              </SelectItem>
              <SelectItem value="30d" className="rounded-lg">
                Last 30 days
              </SelectItem>
              <SelectItem value="7d" className="rounded-lg">
                Last 7 days
              </SelectItem>
            </SelectContent>
          </Select>
        </CardAction>
      </CardHeader>
      <CardContent className="px-2 pt-4 sm:px-6 sm:pt-6">
        <ChartContainer
          config={chartConfig}
          className="aspect-auto h-[250px] w-full"
        >
          <AreaChart data={filteredData}>
            <defs>
              <linearGradient id="fillcurrent" x1="0" y1="0" x2="0" y2="1">
                <stop
                  offset="5%"
                  stopColor="var(--color-current)"
                  stopOpacity={1.0}
                />
                <stop
                  offset="95%"
                  stopColor="var(--color-current)"
                  stopOpacity={0.1}
                />
              </linearGradient>
              <linearGradient id="filltarget" x1="0" y1="0" x2="0" y2="1">
                <stop
                  offset="5%"
                  stopColor="var(--color-target)"
                  stopOpacity={0.8}
                />
                <stop
                  offset="95%"
                  stopColor="var(--color-target)"
                  stopOpacity={0.1}
                />
              </linearGradient>
            </defs>
            <CartesianGrid vertical={false} />
            <XAxis
              dataKey="date"
              tickLine={false}
              axisLine={false}
              tickMargin={8}
              minTickGap={32}
              tickFormatter={(value) => {
                const date = new Date(value)
                return date.toLocaleDateString("en-US", {
                  month: "short",
                  day: "numeric",
                })
              }}
            />
            <ChartTooltip
              cursor={false}
              content={
                <ChartTooltipContent
                  labelFormatter={(value) => {
                    return new Date(value).toLocaleDateString("en-US", {
                      month: "short",
                      day: "numeric",
                    })
                  }}
                  indicator="dot"
                />
              }
            />
            <Area
              dataKey="target"
              type="natural"
              fill="url(#filltarget)"
              stroke="var(--color-target)"
              stackId="a"
            />
            <Area
              dataKey="current"
              type="natural"
              fill="url(#fillcurrent)"
              stroke="var(--color-current)"
              stackId="a"
            />
          </AreaChart>
        </ChartContainer>
      </CardContent>
    </Card>
  )
}
