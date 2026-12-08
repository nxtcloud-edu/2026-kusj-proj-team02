import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { AppPage } from './AppPage';

const state = { profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' }, query: '', sort: 'recommended', filters: {} };
const incomeQuestion = { kind: 'question', state, message: '', question: { field: 'incomeBracket', prompt: '서버가 지정한 질문', benefitCount: 2, canSkip: true } };
const reply = (body: unknown) => ({ ok: true, json: async () => body });

describe('대화 입력 접근성', () => {
  beforeEach(() => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    sessionStorage.clear();
  });
  afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

  test('처리 중에도 입력창이 초점을 유지하고 중복 전송하지 않는다', async () => {
    let finish!: (value: unknown) => void;
    const fetcher = vi.fn().mockReturnValueOnce(new Promise(done => { finish = done; }));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    const input = screen.getByRole('textbox', { name: '대화 답변' });
    const form = input.closest('form')!;
    input.focus();
    fireEvent.change(input, { target: { value: '만 23세 재학생이고 한국 국적이에요' } });
    fireEvent.submit(form);
    expect(input).not.toBeDisabled();
    expect(input).toHaveAttribute('readonly');
    expect(input).toHaveFocus();
    fireEvent.submit(form);
    expect(fetcher).toHaveBeenCalledTimes(1);
    finish(reply(incomeQuestion));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(input).not.toHaveAttribute('readonly');
    expect(input).toHaveFocus();
  });

  test('새 질문이 도착하면 상태 알림 영역으로 알린다', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(reply(incomeQuestion)));
    render(<AppPage />);
    fireEvent.change(screen.getByRole('textbox', { name: '대화 답변' }), { target: { value: '만 23세 재학생이고 한국 국적이에요' } });
    fireEvent.click(screen.getByRole('button', { name: '보내기' }));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(screen.getByText('서버가 지정한 질문', { selector: '[role="status"]' })).toBeInTheDocument();
  });
});
