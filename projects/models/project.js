const mongoose = require("mongoose");

const toolSchema = new mongoose.Schema({
  position: { type: Number, required: true },
  procedure: { type: String, required: true },
  params: { type: mongoose.Schema.Types.Mixed, required: true }, // This field can be any type of object
});

const imgSchema = new mongoose.Schema({
  og_uri: { type: String, required: true },
  new_uri: { type: String, required: true },
  og_img_key: { type: String, required: true },
  og_sha256: { type: String, required: true }, 
  // A project media item can be an image or a video
  media_type: { type: String, enum: ["image", "video"], default: "image" },
  // video characteristics read on upload
  video: {
    type: {
      duration: Number,
      width: Number,
      height: Number,
      fps: Number,
      video_codec: String,
      audio_codec: String,
      format_name: String,
      size_bytes: Number,
    },
    default: undefined,
  },
});


const projectSchema = new mongoose.Schema({
  name: { type: String, required: true },
  user_id: { type: mongoose.Schema.Types.ObjectId, required: true },
  imgs: { type: [imgSchema], default: [] },
  tools: { type: [toolSchema], default: [] },
  version: { type: Number, default: 0 },
  activeToken: { type: Number, default: 0 },
  resultsToken: { type: Number, default: 0 },
  cancelToken: { type: Number, default: 0 },
  committedToken: { type: Number, default: 0 },
  prevCommittedToken: { type: Number, default: 0 },
  committedTools: { type: Array, default: [] },        // snapshot das tools do último commit
  prevCommittedTools: { type: Array, default: [] },    // snapshot anterior para rollback (se o run cancelado chegou a commitar)
  
  dirty: { type: Boolean, default: false },
  dirtyUpdatedAt: { type: Date, default: null }, // opcional
  dirtyBy: { type: mongoose.Schema.Types.ObjectId, default: null }, // opcional


  // número de ferramentas avançadas já “pagas” neste projeto
  chargedAdvancedTools: { type: Number, default: 0 },
  
  // campo de partilhas
  sharedLinks: [
    {
      id: { type: String, required: true }, // UUID usado no link
      permission: {
        type: String,
        enum: ["read", "edit"],
        default: "read",
      },
      createdAt: { type: Date, default: Date.now },
      revoked: { type: Boolean, default: false },
    },
  ],
});

module.exports = mongoose.model("project", projectSchema);
