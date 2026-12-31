export interface BinarizationToolParams {
  threshold: number; // 0-255
}

export interface BorderToolParams {
  borderWidth: number;
  r: number;
  g: number;
  b: number;
}

export interface BrightnessToolParams {
  brightness: number; // 0.0 - 2.0 (1.0 normal image)
}

export interface ContrastToolParams {
  contrastFactor: number; // 0.0 - 2.0 (1.0 normal image)
}

export interface CropToolParams {
  left: number;
  top: number;
  right: number;
  bottom: number;
}

export interface ResizeToolParams {
  width: number;
  height: number;
}

export interface RotateToolParams {
  degrees: number; // 0 - 360
}

// Trim (time cut, video only), in seconds
export interface TrimToolParams {
  start: number;
  end: number;
  // the video this trim belongs to: trim times only make sense per video
  imgId: string;
}

// Silence removal (video only, applies to every video of the project)
export interface RemoveSilencesParams {
  threshold: number; // -60 to -20 dB: quieter than this is silence
  minPause: number; // 0.3 to 5 s: shorter pauses are kept
  margin: number; // 0 to 1000 ms kept before and after speech
  music: boolean; // background music: listen for the voice only
}

// Hides faces and licence plates, in images and videos
export interface AnonymizeToolParams {
  faces: boolean;
  plates: boolean;
  style: "blur" | "pixelate";
  strength: "low" | "medium" | "high";
}

// Cuts to another format following the main face, in images and videos
export interface ReframeToolParams {
  format: "9:16" | "1:1" | "4:5" | "16:9";
}

// Playback speed (video only), from 0.25x to 5x
export interface SpeedToolParams {
  factor: number;
  // the video this speed change belongs to
  imgId: string;
}

export interface SaturationToolParams {
  saturationFactor: number; // 0.0 - 2.0 (1.0 normal image)
}

export type ExpandMode = "reflect" | "edge" | "solid" | "generative";

export type ExpandAiParams = {
  // UI atual
  percent?: number; // 1..200

  top: number;
  right: number;
  bottom: number;
  left: number;

  // modos
  mode?: ExpandMode;

  // solid only
  color?: string;

  // RF40 generative
  prompt?: string;
  negativePrompt?: string;
  seed?: number;
  steps?: number;
  guidance?: number;
};

export interface ExtractFramesParams {
  mode: "count" | "interval";
  count: number;
  interval: number;
  format: "png" | "jpeg";
}

export type ToolParams =
  | BinarizationToolParams
  | BorderToolParams
  | BrightnessToolParams
  | ContrastToolParams
  | CropToolParams
  | ResizeToolParams
  | RotateToolParams
  | SaturationToolParams
  | TrimToolParams
  | SpeedToolParams
  | RemoveSilencesParams
  | AnonymizeToolParams
  | ReframeToolParams
  | ExpandAiParams
  | ExtractFramesParams
  | object;

export type ToolNames =
  | "border"
  | "brightness"
  | "contrast"
  | "cut"
  | "scale"
  | "saturation"
  | "binarization"
  | "rotate"
  | "resize"
  | "watermark"
  | "cut_ai"
  | "upgrade_ai"
  | "bg_remove_ai"
  | "text_ai"
  | "obj_ai"
  | "people_ai"
  | "expand_ai"
  | "trim"
  | "speed"
  | "remove_silences"
  | "anonymize"
  | "reframe"
  | "subtitles"
  | "extract_frames"
  | "project";
