"use client";

import { useState, useEffect } from "react";
import { ForecastChart } from "@/components/forecastChart";
import { useAppContext } from "@/lib/app-context";
import { fetchEnergy, type QuarterLoad } from "@/lib/energy-api";

const temperatureLabels = {
  "open-meteo": "Temperatures from the Open-Meteo forecast.",
  climatology: "Temperatures from historical averages in Gothenburg.",
  mixed: "Temperatures from Open-Meteo and historical averages in Gothenburg.",
};

type ForecastResponse = {
  data: QuarterLoad[];
  forecast: QuarterLoad[];
  temperature_source: keyof typeof temperatureLabels;
};

export default function Page() {
  const { company } = useAppContext();
  const [result, setResult] = useState<{ company: string; data?: ForecastResponse; error?: string }>();
  const selectedCompany = company || "acc";
  const current = result?.company === selectedCompany ? result : undefined;

  useEffect(() => {
    const controller = new AbortController();
    const start = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Stockholm" }).format(new Date());

    fetchEnergy<ForecastResponse>("/optimised-range-production", {
      start,
      days: "14",
      companies: selectedCompany,
      include_forecast: "true",
    }, controller.signal).then((data) => {
      setResult({ company: selectedCompany, data });
    }).catch(() => {
      if (!controller.signal.aborted) {
        setResult({ company: selectedCompany, error: "Could not load the forecast. Check that the backend is running." });
      }
    });

    return () => controller.abort();
  }, [selectedCompany]);

  return (
    <main className="p-4 flex items-center flex-col w-full gap-4">
      {current?.error ? (
        <p role="alert" className="text-red-500 text-sm">{current.error}</p>
      ) : (
        <ForecastChart
          forecast={current?.data?.forecast}
          optimised={current?.data?.data}
          weatherDescription={current?.data && temperatureLabels[current.data.temperature_source]}
        />
      )}
    </main>
  );
}
