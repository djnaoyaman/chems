// One pair of confirmed playback events per mounted catalog selection.
export function createPlaybackTracker(track, itemId) {
 let started = false, completed = false, playing = false;
 return type => {
  if (type === 'playing') {
   playing = true;
   if (!started) { started = true; try { track('music_play', {item_id:itemId}); } catch {} }
  } else if (type === 'ended') {
   if (started && playing && !completed) { completed = true; try { track('music_complete', {item_id:itemId}); } catch {} }
   playing = false;
  } else if (['paused','error','unavailable','unstarted','cued','autoplay-blocked'].includes(type)) {
   playing = false;
  }
 };
}
