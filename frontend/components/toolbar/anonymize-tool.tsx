// Hides faces and licence plates in every image and video of the project.
import { useEffect, useState } from "react";
import { VenetianMask } from "lucide-react";
import { ToolbarButton } from "./toolbar-button";
import { Button } from "../ui/button";
import { Checkbox } from "../ui/checkbox";
import { Label } from "../ui/label";
import { useProjectInfo, useUnsavedChanges } from "@/providers/project-provider";
import { AnonymizeToolParams } from "@/lib/tool-types";

const DEFAULTS: AnonymizeToolParams = { faces: true, plates: true, style: "blur", strength: "medium" };

function Choice<T extends string>({ label, options, value, onChange }: {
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

export default function AnonymizeTool({ disabled }: { disabled: boolean }) {
  const [open, setOpen] = useState(false);
  const [params, setParams] = useState<AnonymizeToolParams>(DEFAULTS);
  const project = useProjectInfo();
  const { setHasUnsavedChanges } = useUnsavedChanges();

  useEffect(() => {
    const saved = project.tools.find((t) => t.procedure === "anonymize");
    setParams({ ...DEFAULTS, ...(saved?.params as AnonymizeToolParams | undefined) });
  }, [open, project.tools]);

  const update = (changes: Partial<AnonymizeToolParams>) => {
    setParams((value) => ({ ...value, ...changes }));
    setHasUnsavedChanges(true);
  };

  return (
    <ToolbarButton
      open={open}
      setOpen={setOpen}
      tool={{ procedure: "anonymize", params }}
      icon={VenetianMask}
      label="Hide faces and plates"
      isPremium
      disabled={disabled}
      saveDisabled={!params.faces && !params.plates}
      onDefault={() => {
        setParams(DEFAULTS);
        setHasUnsavedChanges(false);
      }}
    >
      <div className="space-y-3 max-w-72">
        {([["faces", "Faces"], ["plates", "Licence plates"]] as const).map(([name, label]) => (
          <div key={name} className="flex items-center gap-2">
            <Checkbox
              id={`anonymize-${name}`}
              checked={params[name]}
              onCheckedChange={(checked) => update({ [name]: checked === true })}
            />
            <Label htmlFor={`anonymize-${name}`} className="text-xs">{label}</Label>
          </div>
        ))}
        <Choice
          label="Style"
          options={{ blur: "Blur", pixelate: "Pixelate" }}
          value={params.style}
          onChange={(style) => update({ style })}
        />
        <Choice
          label="Strength"
          options={{ low: "Low", medium: "Medium", high: "High" }}
          value={params.strength}
          onChange={(strength) => update({ strength })}
        />
        {!params.faces && !params.plates && (
          <p role="alert" className="text-xs text-destructive">Choose faces, licence plates or both.</p>
        )}
        <p className="text-xs text-muted-foreground">
          Applies to every file of this project. Detection is automatic and can miss
          some, such as faces turned away: check the result before sharing it.
        </p>
      </div>
    </ToolbarButton>
  );
}
