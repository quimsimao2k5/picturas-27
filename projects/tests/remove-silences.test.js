const test = require('node:test');
const assert = require('node:assert/strict');
const { imageTools, insertPipelineTool, unsupportedVideoTools, validatePipeline, videoLane, videoOps, videoPipeline } = require('../utils/video');

const silences = (params) => [{ position: 0, procedure: 'remove_silences', params }];
const balanced = { threshold: -35, minPause: 0.7, margin: 150, music: false };

test('applies to every video in the fast queue and is skipped by images', () => {
  const project = {
    imgs: [{ _id: 'a', media_type: 'video' }, { _id: 'b', media_type: 'video' }, { _id: 'c', media_type: 'image' }],
    tools: [...silences(balanced), { position: 1, procedure: 'brightness', params: { brightness: 1.2 } }],
  };
  assert.deepEqual(imageTools(project).map((t) => t.procedure), ['brightness']);
  assert.deepEqual(videoPipeline(project, 'b').map((t) => t.procedure), ['remove_silences', 'brightness']);
  assert.deepEqual(unsupportedVideoTools(project), []);
  assert.equal(videoLane(videoPipeline(project, 'a')), 'video_fast');
  assert.equal(videoOps(project), 4);
});

test('options must be inside the documented ranges', () => {
  for (const params of [balanced, {}, { threshold: -60, minPause: 0.3, margin: 0 }, { threshold: -20, minPause: 5, margin: 1000, music: true }]) {
    assert.equal(validatePipeline(silences(params)), null);
  }
  for (const params of [undefined, null, [], 'x', { imgId: 'a' }, { threshold: -61 }, { threshold: '-35' }, { threshold: null },
    { minPause: 0.2 }, { minPause: NaN }, { margin: 1001 }, { music: 'yes' }]) {
    assert.match(validatePipeline(silences(params)), /Silence removal/, JSON.stringify(params));
  }
});

test('is added before frame extraction, whose rules still apply', () => {
  const extract = { procedure: 'extract_frames', params: { mode: 'count', count: 3, format: 'png' } };
  const tools = insertPipelineTool([{ ...extract, position: 0 }], silences(balanced)[0]);
  assert.deepEqual(tools.map((t) => t.procedure), ['remove_silences', 'extract_frames']);
  assert.equal(validatePipeline(tools), null);
  assert.match(validatePipeline([...tools].reverse().map((t, position) => ({ ...t, position }))), /last tool/);
});
