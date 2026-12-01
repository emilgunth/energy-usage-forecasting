"use client";
import Link from "next/link";
import { ComboboxDemo } from "./combobox";
import { NavigationMenu, NavigationMenuItem, NavigationMenuList } from "./ui/navigation-menu";
import { DatePicker } from "./date-picker";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

export default function Header() {
  const pathname = usePathname()

  return (
    <header className="z-20 sticky top-0 flex h-16 shrink-0 items-center gap-6 border-b px-4 bg-background w-full">
      <p className="text-lg font-semibold">Energy Usage Forecasting</p>
      <NavigationMenu>
        <NavigationMenuList>
          <NavigationMenuItem>
            <Link
              href="/"
              className={cn("bg-background hover:bg-muted hover:text-accent-foreground group inline-flex h-10 w-max items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition-colors", pathname === "/" ? "underline underline-offset-4" : "")}
            >
              Home
            </Link>
          </NavigationMenuItem>
          <NavigationMenuItem>
            <Link
              href="/historic"
              className={cn("bg-background hover:bg-muted hover:text-accent-foreground group inline-flex h-10 w-max items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition-colors", pathname === "/historic" ? "underline underline-offset-4" : "")}
            >
              Historic
            </Link>
          </NavigationMenuItem>
          <NavigationMenuItem>
            <Link
              href="/forecast"
              className={cn("bg-background hover:bg-muted hover:text-accent-foreground group inline-flex h-10 w-max items-center justify-center rounded-md px-4 py-2 text-sm font-medium transition-colors", pathname === "/forecast" ? "underline underline-offset-4" : "")}
            >
              Forecast
            </Link>
          </NavigationMenuItem>

        </NavigationMenuList>
      </NavigationMenu>
      <div className="flex gap-2 ml-auto">
        {pathname === '/historic' && (
          <DatePicker />
        )}
        <ComboboxDemo />
      </div>

    </header>

  );
}
