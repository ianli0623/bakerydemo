import assert from 'node:assert/strict';
import test from 'node:test';
import { NavigationDisclosureController } from '../app/utils/navigation-disclosure.ts';

test('desktop mouse hover opens the submenu and leaving closes it', () => {
  const menu = new NavigationDisclosureController();
  menu.pointerEnter('mouse', true);
  assert.equal(menu.open, true);
  menu.pointerLeave('mouse', false);
  assert.equal(menu.open, false);
});

test('touch, pen and non-hover layouts do not auto-open the submenu', () => {
  for (const [pointerType, canHover] of [
    ['touch', true],
    ['pen', true],
    ['mouse', false],
  ] as const) {
    const menu = new NavigationDisclosureController();
    menu.pointerEnter(pointerType, canHover);
    assert.equal(menu.open, false);
  }
});

test('lifting a touch pointer does not close a manually opened submenu', () => {
  const menu = new NavigationDisclosureController();
  menu.toggle();
  menu.pointerLeave('touch', false);
  assert.equal(menu.open, true);
  menu.toggle();
  assert.equal(menu.open, false);
});

test('leaving with the pointer keeps the submenu open while a link has focus', () => {
  const menu = new NavigationDisclosureController();
  menu.pointerEnter('mouse', true);
  menu.pointerLeave('mouse', true);
  assert.equal(menu.open, true);
  menu.focusOut(true);
  assert.equal(menu.open, true);
  menu.focusOut(false);
  assert.equal(menu.open, false);
});

test('moving keyboard focus away does not hide a submenu still hovered by the mouse', () => {
  const menu = new NavigationDisclosureController();
  menu.pointerEnter('mouse', true);
  menu.focusOut(false);
  assert.equal(menu.open, true);
  menu.pointerLeave('mouse', false);
  assert.equal(menu.open, false);
});

test('Escape dismisses hovered content until the mouse leaves and enters again', () => {
  const menu = new NavigationDisclosureController();
  menu.pointerEnter('mouse', true);
  menu.dismiss();
  menu.focusOut(true);
  assert.equal(menu.open, false);
  menu.pointerLeave('mouse', false);
  assert.equal(menu.open, false);
  menu.pointerEnter('mouse', true);
  assert.equal(menu.open, true);
});

test('navigation and outside dismissal clear the hover state', () => {
  const menu = new NavigationDisclosureController();
  menu.pointerEnter('mouse', true);
  menu.close();
  assert.equal(menu.open, false);
  menu.toggle();
  menu.focusOut(false);
  assert.equal(menu.open, false);
});
