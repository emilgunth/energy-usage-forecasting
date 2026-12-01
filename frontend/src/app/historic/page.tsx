"use client";

import { useState, useEffect } from "react";
import { useAppContext } from "@/lib/app-context";
import { format } from "date-fns";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { CustomChartBar1 } from "@/components/barChart1";
import { Skeleton } from "@/components/ui/skeleton";
import { fetchEnergy, type QuarterLoad } from "@/lib/energy-api";

export default function Page() {
  const { company, date } = useAppContext();
  const [result, setResult] = useState<{ key: string; data?: QuarterLoad[]; error?: boolean }>();
  const file = company || "acc";
  const start = date?.from ? format(date.from, "yyyy-MM-dd") : "";
  const end = date?.to ? format(date.to, "yyyy-MM-dd") : start;
  const key = `${file}/${start}/${end}`;
  const current = result?.key === key ? result : undefined;

  useEffect(() => {
    if (!start) return;
    const controller = new AbortController();

    fetchEnergy<QuarterLoad[]>("/data-quarter", { start, end, file }, controller.signal).then((data) => {
      setResult({ key, data });
    }).catch(() => {
      if (!controller.signal.aborted) setResult({ key, error: true });
    });

    return () => controller.abort();
  }, [start, end, file, key]);

  return (
    <main className="p-4 flex items-center flex-col w-full gap-4">
      <Card className="@container/card w-full">
        <CardHeader>
          <CardTitle>Historical Energy Usage</CardTitle>
          <CardDescription>Hourly readings split into estimated 15-minute intervals.</CardDescription>
        </CardHeader>
        <CardContent>
          {!start ? <p>Select a date range.</p> : current?.error ? (
            <p role="alert" className="text-red-500 text-sm">Could not load historical usage. Check that the backend is running.</p>
          ) : !current?.data ? (
            <Skeleton className="h-48 w-full" />
          ) : (
            <CustomChartBar1 data={current.data} />
          )}
        </CardContent>
      </Card>
    </main>
  );
}
