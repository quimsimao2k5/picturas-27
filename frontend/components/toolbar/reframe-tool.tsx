// Cuts every image and video of the project to another format, following the people in it.
import { useEffect, useState } from "react";
import { ScanFace } from "lucide-react";
import { ToolbarButton } from "./toolbar-button";
import { Choice } from "./choice";
import { useProjectInfo, useUnsavedChanges } from "@/providers/project-provider";
import { ReframeToolParams } from "@/lib/tool-types";

const DEFAULTS: ReframeToolParams = { format: "9:16" };

const USES: Record<ReframeToolParams["format"], string> = {
  "9:16": "Vertical: stories, reels and shorts.",
  "4:5": "Portrait posts.",
  "1:1": "Square posts.",
  "16:9": "Landscape: television and most players.",
};

export default function ReframeTool({ disabled }: { disabled: boolean }) {
  const [open, setOpen] = useState(false);
  const [params, setParams] = useState<ReframeToolParams>(DEFAULTS);
  const project = useProjectInfo();
  const { setHasUnsavedChanges } = useUnsavedChanges();
  const saved = project.tools.find((t) => t.procedure === "reframe");
  // Captions are part of the picture once added, so a later cut would cut them too
  const cutsCaptions = project.tools.some(
    (t) => t.procedure === "subtitles" && (!saved || t.position < saved.position),
  );

  useEffect(() => {
    const current = project.tools.find((t) => t.procedure === "reframe");
    setParams({ ...DEFAULTS, ...(current?.params as ReframeToolParams | undefined) });
  }, [open, project.tools]);

  return (
    <ToolbarButton
      open={open}
      setOpen={setOpen}
      tool={{ procedure: "reframe", params }}
      icon={ScanFace}
      label="Reframe"
      isPremium
      disabled={disabled}
      onDefault={() => {
        setParams(DEFAULTS);
        setHasUnsavedChanges(false);
      }}
    >
      <div className="space-y-3 max-w-72">
        <Choice
          label="Format"
          options={{ "9:16": "9:16", "4:5": "4:5", "1:1": "1:1", "16:9": "16:9" }}
          value={params.format}
          onChange={(format) => {
            setParams({ format });
            setHasUnsavedChanges(true);
          }}
        />
        <p className="text-xs">{USES[params.format]}</p>
        {cutsCaptions && (
          <p role="alert" className="text-xs text-destructive">
            The subtitles come first, so they will be cut too. After saving, drag this tool above
            them in the list of applied tools.
          </p>
        )}
        <p className="text-xs text-muted-foreground">
          Applies to every file of this project. The cut follows the main face; without
          faces it stays in the centre.
        </p>
      </div>
    </ToolbarButton>
  );
}
