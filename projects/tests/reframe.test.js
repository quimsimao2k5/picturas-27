const test = require('node:test');
const assert = require('node:assert/strict');
const { imageTools, unsupportedVideoTools, validatePipeline, videoLane, videoOps, videoPipeline } = require('../utils/video');

const reframe = (params) => ({ position: 0, procedure: 'reframe', params });

test('applies to images and videos, which go to the vision queue', () => {
  const project = {
    imgs: [{ _id: 'v', media_type: 'video' }, { _id: 'i', media_type: 'image' }],
    tools: [reframe({ format: '1:1' })],
  };
  assert.equal(imageTools(project).length, 1);
  assert.deepEqual(unsupportedVideoTools(project), []);
  assert.equal(videoLane(videoPipeline(project, 'v')), 'video_vision');
  assert.equal(videoOps(project), 1);
});

test('options', () => {
  for (const params of [undefined, {}, { format: '9:16' }, { format: '1:1' }, { format: '4:5' }, { format: '16:9' }]) {
    assert.equal(validatePipeline([reframe(params)]), null);
  }
  for (const params of [[], 'x', { format: '4:3' }, { format: 5 }, { format: null }, { format: ['9:16'] }]) {
    assert.ok(validatePipeline([reframe(params)]), JSON.stringify(params));
  }
});

test('only once in a pipeline', () => {
  assert.match(validatePipeline([reframe(), { ...reframe(), position: 1 }]), /Only one/);
});
