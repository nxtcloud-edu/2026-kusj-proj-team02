import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test } from 'vitest';
import { AccountView } from '../auth/AccountView';
import { Panel } from './Panel';

const auth = { loggedIn: false, handleAuth: async () => undefined, authError: '', continueAsGuest: () => undefined };

describe('전체 화면 계정 패널', () => {
  beforeEach(() => {
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });
  afterEach(() => { cleanup(); document.body.replaceChildren(); });

  test('열리면 화면 제목에 초점을 두고, 닫으면 연 버튼으로 돌아간다', () => {
    const opener = document.createElement('button');
    document.body.append(opener);
    opener.focus();
    const { unmount } = render(<Panel title="내 계정" full onClose={() => undefined}><AccountView auth={auth} onClose={() => undefined} /></Panel>);
    expect(screen.getByRole('heading', { level: 1 })).toHaveFocus();
    unmount();
    expect(opener).toHaveFocus();
  });
});
