import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

export function segmentedTabClass(isActive) {
  return cn(
    "rounded-md text-xs font-medium transition-all duration-200 ease-out cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1F6F54] focus-visible:ring-offset-1",
    isActive
      ? "bg-[#E8F4F0] text-[#1F6F54] border border-[#C6E4DA] shadow-xs font-semibold"
      : "text-[#555555] bg-transparent border border-transparent hover:bg-[#E8F4F0]/50 hover:text-[#1F6F54]"
  );
}
