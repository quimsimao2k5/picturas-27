// A row of buttons to pick one of a few options.
import { Button } from "../ui/button";

export function Choice<T extends string>({ label, options, value, onChange }: {
  label: string;
  options: Record<T, string>;
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div className="space-y-1">
      <span className="text-xs">{label}</span>
      <div className="flex gap-1">
        {(Object.keys(options) as T[]).map((option) => (
          <Button
            key={option}
            variant={option === value ? "default" : "outline"}
            aria-pressed={option === value}
            className="h-6 flex-1 px-2 text-xs"
            onClick={() => onChange(option)}
          >
            {options[option]}
          </Button>
        ))}
      </div>
    </div>
  );
}
