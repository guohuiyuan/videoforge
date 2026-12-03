import React, { useEffect, useState } from "react";
import { Audio, continueRender, delayRender, staticFile } from "remotion";

const availabilityCache = new Map<string, boolean>();
const inflightProbes = new Map<string, Promise<boolean>>();

async function probeAsset(url: string): Promise<boolean> {
  const cached = availabilityCache.get(url);
  if (cached !== undefined) return cached;
  const pending = inflightProbes.get(url);
  if (pending) return pending;

  const job = (async () => {
    try {
      let res = await fetch(url, { method: "HEAD" });
      if (res.status === 405) {
        res = await fetch(url, { method: "GET", headers: { Range: "bytes=0-0" } });
      }
      const ok = res.ok;
      availabilityCache.set(url, ok);
      return ok;
    } catch {
      availabilityCache.set(url, false);
      return false;
    } finally {
      inflightProbes.delete(url);
    }
  })();

  inflightProbes.set(url, job);
  return job;
}

export interface OptionalAudioProps {
  src?: string;
  volume?: number | ((frame: number) => number);
  loop?: boolean;
  startFrom?: number;
  endAt?: number;
  playbackRate?: number;
  muted?: boolean;
}

export const OptionalAudio: React.FC<OptionalAudioProps> = ({
  src,
  volume,
  loop,
  startFrom,
  endAt,
  playbackRate,
  muted,
}) => {
  const url = src ? staticFile(src) : null;
  const [available, setAvailable] = useState<boolean>(() => {
    if (!url) return false;
    return availabilityCache.get(url) ?? false;
  });

  useEffect(() => {
    if (!url) {
      setAvailable(false);
      return;
    }
    const cached = availabilityCache.get(url);
    if (cached !== undefined) {
      setAvailable(cached);
      return;
    }

    let cancelled = false;
    const handle = delayRender(`OptionalAudio:${src}`);
    probeAsset(url).then((ok) => {
      if (!cancelled) setAvailable(ok);
      continueRender(handle);
    });
    return () => {
      cancelled = true;
      continueRender(handle);
    };
  }, [url, src]);

  if (!url || !available) return null;

  return (
    <Audio
      src={url}
      volume={volume}
      loop={loop}
      startFrom={startFrom}
      endAt={endAt}
      playbackRate={playbackRate}
      muted={muted}
    />
  );
};
