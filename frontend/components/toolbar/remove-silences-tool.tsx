// Silence removal, video only and project-wide: no imgId, so it applies to every video.
import { useEffect, useState } from "react";
import { AudioLines } from "lucide-react";
import { ToolbarButton } from "./toolbar-button";
import { Button } from "../ui/button";
import { Checkbox } from "../ui/checkbox";
import { Label } from "../ui/label";
import { Slider } from "../ui/slider";
import { useCurrentImage, useProjectInfo, useUnsavedChanges } from "@/providers/project-provider";
import { isVideo } from "@/lib/projects";
import { RemoveSilencesParams } from "@/lib/tool-types";

type Options = Omit<RemoveSilencesParams, "music">;

const PROFILES: Record<string, Options> = {
  Gentle: { threshold: -40, minPause: 1, margin: 250 },
  Balanced: { threshold: -35, minPause: 0.7, margin: 150 },
  Aggressive: { threshold: -30, minPause: 0.4, margin: 80 },
};
const DEFAULTS: RemoveSilencesParams = { ...PROFILES.Balanced, music: false };

const SLIDERS: { name: keyof Options; label: string; unit: string; min: number; max: number; step: number }[] = [
  { name: "threshold", label: "Silence is below", unit: "dB", min: -60, max: -20, step: 1 },
  { name: "minPause", label: "Shortest pause to cut", unit: "s", min: 0.3, max: 5, step: 0.1 },
  { name: "margin", label: "Keep around speech", unit: "ms", min: 0, max: 1000, step: 10 },
];

export default function RemoveSilencesTool({ disabled }: { disabled: boolean }) {
  const [open, setOpen] = useState(false);
  const [params, setParams] = useState<RemoveSilencesParams>(DEFAULTS);
  const project = useProjectInfo();
  const currentImage = useCurrentImage();
  const { setHasUnsavedChanges } = useUnsavedChanges();

  useEffect(() => {
    const saved = project.tools.find((t) => t.procedure === "remove_silences");
    setParams({ ...DEFAULTS, ...(saved?.params as RemoveSilencesParams | undefined) });
  }, [open, project.tools]);

  const update = (changes: Partial<RemoveSilencesParams>) => {
    setParams((value) => ({ ...value, ...changes }));
    setHasUnsavedChanges(true);
  };

  return (
    <ToolbarButton
      open={open}
      setOpen={setOpen}
      tool={{ procedure: "remove_silences", params }}
      icon={AudioLines}
      label="Remove silences"
      disabled={disabled}
      previewDisabled={!currentImage || !isVideo(currentImage)}
      onDefault={() => {
        setParams(DEFAULTS);
        setHasUnsavedChanges(false);
      }}
    >
      <div className="space-y-3 max-w-72">
        <p className="text-xs text-muted-foreground">
          Cuts the pauses in every video of this project, sound and picture together.
        </p>
        <div className="flex gap-1">
          {Object.entries(PROFILES).map(([name, options]) => {
            const active = SLIDERS.every((s) => params[s.name] === options[s.name]);
            return (
              <Button
                key={name}
                variant={active ? "default" : "outline"}
                aria-pressed={active}
                className="h-6 flex-1 px-2 text-xs"
                onClick={() => update(options)}
              >
                {name}
              </Button>
            );
          })}
        </div>
        {SLIDERS.map(({ name, label, unit, min, max, step }) => (
          <div key={name} className="space-y-1">
            <div className="flex justify-between text-xs">
              <span>{label}</span>
              <span className="font-semibold">{params[name]} {unit}</span>
            </div>
            <Slider
              aria-label={label}
              min={min}
              max={max}
              step={step}
              value={[params[name]]}
              onValueChange={(v) => update({ [name]: v[0] })}
            />
          </div>
        ))}
        <div className="flex items-center gap-2">
          <Checkbox
            id="silences-music"
            checked={params.music}
            onCheckedChange={(checked) => update({ music: checked === true })}
          />
          <Label htmlFor="silences-music" className="text-xs">There is background music</Label>
        </div>
        <p className="text-xs text-muted-foreground">
          Preview shows the first seconds after the cuts and how much shorter the
          video gets.
        </p>
      </div>
    </ToolbarButton>
  );
}
