"use client";
import { createContext, useContext, useState, ReactNode } from "react";
import { DateRange } from "react-day-picker";

// Define the shape of the context
interface AppContextType {
  company: string | undefined;
  setCompany: (value: string | undefined) => void;
  date: DateRange | undefined;
  setDate: (value: DateRange | undefined) => void;
}

// Create the context
const AppContext = createContext<AppContextType | undefined>(undefined);

// Provider component
export function AppProvider({ children }: { children: ReactNode }) {
  const [company, setCompany] = useState<string | undefined>("acc");
  const [date, setDate] = useState<DateRange | undefined>({
    from: new Date(),
    to: new Date(),
  });

  return (
    <AppContext.Provider
      value={{
        company,
        setCompany,
        date,
        setDate,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

// Custom hook for easy access
export function useAppContext() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error("useAppContext must be used within an AppProvider");
  }
  return context;
}
