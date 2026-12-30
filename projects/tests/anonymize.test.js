const test = require('node:test');
const assert = require('node:assert/strict');
const { imageTools, unsupportedVideoTools, validatePipeline, videoLane, videoOps, videoPipeline } = require('../utils/video');

const anonymize = (params) => [{ position: 0, procedure: 'anonymize', params }];

test('applies to images and videos, which go to the vision queue', () => {
  const project = {
    imgs: [{ _id: 'v', media_type: 'video' }, { _id: 'i', media_type: 'image' }],
    tools: anonymize({ faces: true, plates: false, style: 'blur', strength: 'high' }),
  };
  assert.equal(imageTools(project).length, 1);
  assert.deepEqual(unsupportedVideoTools(project), []);
  assert.equal(videoLane(videoPipeline(project, 'v')), 'video_vision');
  assert.equal(videoOps(project), 1);
});

test('options', () => {
  for (const params of [undefined, {}, { faces: false }, { style: 'pixelate', strength: 'low' }]) {
    assert.equal(validatePipeline(anonymize(params)), null);
  }
  for (const params of [[], 'x', { faces: 'yes' }, { faces: false, plates: false }, { style: 'sticker' }, { strength: 5 }]) {
    assert.ok(validatePipeline(anonymize(params)), JSON.stringify(params));
  }
});
