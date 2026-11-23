import test from 'node:test';
import assert from 'node:assert/strict';
import {createPlaybackTracker} from '../src/listening/analytics.mjs';
test('confirmed states only, with one start and completion per selected mount',()=>{
 const calls=[],onState=createPlaybackTracker((...args)=>calls.push(args),'epd-01');
 for(const state of ['ready','paused','ended','playing','playing','buffering','paused','ended'])onState(state);
 assert.deepEqual(calls,[['music_play',{item_id:'epd-01'}]]);
 for(const state of ['playing','ended','ended','playing','ended'])onState(state);
 assert.deepEqual(calls,[['music_play',{item_id:'epd-01'}],['music_complete',{item_id:'epd-01'}]]);
 const next=createPlaybackTracker((...args)=>calls.push(args),'epd-02');next('playing');assert.equal(calls.length,3);
});
test('analytics failures never interrupt playback',()=>{
 const onState=createPlaybackTracker(()=>{throw Error('blocked')},'epd-03');
 assert.doesNotThrow(()=>{onState('playing');onState('ended');});
});
