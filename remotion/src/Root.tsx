import React from 'react';
import {Composition} from 'remotion';
import {GitaReel, DEFAULT_PROPS, GitaReelProps} from './GitaReel';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="GitaReel"
    component={GitaReel as unknown as React.FC<Record<string, unknown>>}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={679}
    defaultProps={DEFAULT_PROPS}
    calculateMetadata={(({props}: {props: GitaReelProps}) => ({
      durationInFrames: Math.round(
        props.scenes.reduce((a, s) => a + s.durationSec, 0) * 30,
      ),
    })) as never}
  />
);
