"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { addDays, format } from "date-fns";
import { CustomChartBar } from "@/components/barChart";
import { Skeleton } from "@/components/ui/skeleton";
import { useAppContext } from "@/lib/app-context";
import { fetchEnergy, type HourlyLoad, type QuarterLoad } from "@/lib/energy-api";

type History = {
  company: string;
  hourly?: HourlyLoad[];
  quarters?: QuarterLoad[];
  error?: boolean;
};

export default function Dashboard() {
  const { company } = useAppContext();
  const [history, setHistory] = useState<History>();
  const file = company || "acc";

  useEffect(() => {
    const controller = new AbortController();
    const now = new Date();
    const params = { start: format(now, "yyyy-MM-dd"), end: format(addDays(now, 1), "yyyy-MM-dd"), file };

    Promise.all([
      fetchEnergy<HourlyLoad[]>("/data", params, controller.signal),
      fetchEnergy<QuarterLoad[]>("/data-quarter", params, controller.signal),
    ]).then(([hourly, quarters]) => {
      setHistory({ company: file, hourly, quarters });
    }).catch(() => {
      if (!controller.signal.aborted) setHistory({ company: file, error: true });
    });

    return () => controller.abort();
  }, [file]);

  const current = history?.company === file ? history : undefined;
  return (
    <main className="p-4 flex flex-col gap-4 w-full">
      <Link href="/forecast" className="self-start text-sm font-medium underline underline-offset-4">
        See the 14-day energy forecast
      </Link>
      {current?.error ? (
        <p role="alert" className="text-red-500 text-sm">Could not load historical usage. Check that the backend is running.</p>
      ) : current?.hourly && current.quarters ? (
        <CustomChartBar
          data24={current.hourly.slice(0, 24)}
          data48={current.hourly}
          dataq24={current.quarters.slice(0, 24)}
          dataq48={current.quarters}
          dataLine24={current.hourly.slice(0, 24)}
          dataLine48={current.hourly}
        />
      ) : (
        <Skeleton className="h-48 w-full" />
      )}
    </main>
  );
}
