import React from "react";

export default function SiteLogo({ site }) {
  switch (site) {
    case "wttj":
      return (
        <span className="w-4 h-4 rounded-sm bg-[#FFCD00] text-[#1A1A1A] font-black text-[9px] flex items-center justify-center shrink-0 shadow-xs">
          W
        </span>
      );
    case "hellowork":
      return (
        <span className="w-4 h-4 rounded-sm bg-[#E4003A] text-white font-extrabold text-[8px] flex items-center justify-center shrink-0 shadow-xs">
          HW
        </span>
      );
    case "indeed":
      return (
        <span className="w-4 h-4 rounded-sm bg-[#2164F3] text-white font-extrabold text-[10px] flex items-center justify-center shrink-0 shadow-xs">
          i
        </span>
      );
    case "linkedin":
      return (
        <span className="w-4 h-4 rounded-sm bg-[#0A66C2] text-white font-bold text-[9px] flex items-center justify-center shrink-0 shadow-xs">
          in
        </span>
      );
    default:
      return null;
  }
}
