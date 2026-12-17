import React from "react";
import {
  Listbox,
  ListboxButton,
  ListboxOption,
  ListboxOptions
} from "@headlessui/react";
import { ChevronDown, Check } from "lucide-react";

/**
 * Menu déroulant personnalisé et accessible basé sur Headless UI Listbox.
 * - Option sélectionnée : fond vert (#1F6F54), texte blanc.
 * - Survol / navigation clavier : fond vert clair (#E8F4F0), texte foncé (#1A1A1A).
 */
export default function CustomSelect({
  value,
  onChange,
  options = [],
  placeholder = "Sélectionner...",
  buttonClassName = ""
}) {
  const selectedOption = options.find((opt) => opt.value === value) || options[0];
  const displayLabel = selectedOption
    ? `${selectedOption.label}${selectedOption.count ? ` (${selectedOption.count})` : ""}`
    : placeholder;

  return (
    <Listbox value={value} onChange={onChange}>
      <div className="relative">
        <ListboxButton
          className={`w-full flex items-center justify-between gap-2 bg-[#F6F6F4] border border-[#E4E4E0] rounded-lg px-3 py-1.5 text-xs text-[#1A1A1A] text-left focus:outline-none focus:border-[#1F6F54] data-[open]:border-[#1F6F54] transition-colors cursor-pointer ${buttonClassName}`}
        >
          <span className="truncate">{displayLabel}</span>
          <ChevronDown className="w-3.5 h-3.5 text-[#555555] shrink-0" />
        </ListboxButton>

        <ListboxOptions
          transition
          className="absolute z-50 mt-1 w-full max-h-60 overflow-y-auto rounded-lg border border-[#E4E4E0] bg-white py-1 text-xs shadow-lg focus:outline-none transition duration-100 ease-out data-[closed]:opacity-0 data-[closed]:scale-95"
        >
          {options.map((opt) => {
            const labelText = `${opt.label}${opt.count ? ` (${opt.count})` : ""}`;
            return (
              <ListboxOption
                key={String(opt.value)}
                value={opt.value}
                className="group relative flex items-center justify-between gap-2 px-3 py-2 cursor-pointer select-none text-[#1A1A1A] data-[focus]:bg-[#E8F4F0] data-[focus]:text-[#1A1A1A] data-[selected]:bg-[#1F6F54] data-[selected]:text-white data-[selected]:font-medium data-[selected]:data-[focus]:bg-[#185943] data-[selected]:data-[focus]:text-white"
              >
                <span className="truncate">{labelText}</span>
                <Check className="w-3.5 h-3.5 shrink-0 opacity-0 group-data-[selected]:opacity-100 text-white" />
              </ListboxOption>
            );
          })}
        </ListboxOptions>
      </div>
    </Listbox>
  );
}
