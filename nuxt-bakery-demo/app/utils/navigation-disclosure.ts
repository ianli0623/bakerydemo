export class NavigationDisclosureController {
  open = false;
  private pointerInside = false;

  pointerEnter(pointerType: string, canHover: boolean): void {
    if (pointerType !== 'mouse' || !canHover) return;
    this.pointerInside = true;
    this.open = true;
  }

  pointerLeave(pointerType: string, focusWithin: boolean): void {
    if (pointerType !== 'mouse') return;
    this.pointerInside = false;
    if (!focusWithin) this.open = false;
  }

  focusOut(focusWithin: boolean): void {
    if (!focusWithin && !this.pointerInside) this.open = false;
  }

  toggle(): void {
    this.open = !this.open;
  }

  dismiss(): void {
    // Keep hover state until pointerleave so Escape is not undone by focus.
    this.open = false;
  }

  close(): void {
    this.open = false;
    this.pointerInside = false;
  }
}
