import type { BakeryHeroSlideBlock } from '../../shared/types/bakery.ts';

export interface HomeSlide {
  id: string;
  src: string;
  alt: string;
  width: number;
  height: number;
}

export function toHomeSlides(
  blocks: BakeryHeroSlideBlock[] | null | undefined,
): HomeSlide[] {
  if (!Array.isArray(blocks)) return [];
  return blocks.flatMap((block) => {
    if (block?.type !== 'slide') return [];
    const rendition = block.value?.image?.meta?.rendition;
    const src = (rendition?.full_url || rendition?.url || '').trim();
    const alt = (block.value?.alt_text || '').trim();
    if (
      !rendition ||
      !alt ||
      !Number.isFinite(rendition.width) ||
      rendition.width <= 0 ||
      !Number.isFinite(rendition.height) ||
      rendition.height <= 0 ||
      !/^(https?:\/\/|\/(?!\/))/i.test(src)
    )
      return [];
    return [
      {
        id: block.id,
        src,
        alt,
        width: rendition.width,
        height: rendition.height,
      },
    ];
  });
}

export class HomeCarouselController {
  count: number;
  activeIndex = 0;
  playing = false;

  constructor(count: number) {
    this.count = count;
  }

  get canRotate(): boolean {
    return this.count > 1;
  }

  start(): void {
    this.playing = this.canRotate;
  }
  pause(): void {
    this.playing = false;
  }

  next(): void {
    this.pause();
    this.advance(1);
  }

  previous(): void {
    this.pause();
    this.advance(-1);
  }

  tick(): void {
    if (this.playing) this.advance(1);
  }

  reset(count: number): void {
    this.count = count;
    this.activeIndex = 0;
    this.pause();
  }

  private advance(direction: number): void {
    this.activeIndex = this.canRotate
      ? (this.activeIndex + direction + this.count) % this.count
      : 0;
  }
}
