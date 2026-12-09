import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import { Panel } from './Panel';


describe('전체 화면 패널', () => {
  beforeEach(() => {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });
  afterEach(() => { cleanup(); document.body.replaceChildren(); });

  test('열리면 화면 제목에 초점을 두고, 닫으면 연 버튼으로 돌아간다', () => {
    const opener = document.createElement('button');
    document.body.append(opener);
    opener.focus();
    const { unmount } = render(<Panel title="혜택 안내" full onClose={() => undefined}><h1 tabIndex={-1} data-autofocus>혜택 안내</h1></Panel>);
    expect(screen.getByRole('heading', { level: 1 })).toHaveFocus();
    unmount();
    expect(opener).toHaveFocus();
  });
});
