import {Composition, registerRoot} from 'remotion';
import {Launch} from './Launch';
import t from './timing.json';
registerRoot(() => <Composition id="launch" component={Launch} width={1920} height={1080} fps={30} durationInFrames={Math.round(t.beats.stop * 30)} />);
