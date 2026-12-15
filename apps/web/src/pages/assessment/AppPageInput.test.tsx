import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { AppPage } from './AppPage';
import { completeOnboarding, readyFetcher, webResponse } from './testUtils';

const incomeQuestion = webResponse({ kind: 'question', message: '', question: {
  field: 'incomeBracket', prompt: '서버가 지정한 질문', benefitCount: 2, canSkip: true, suggestedReplies: [],
}, state: {
  profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' },
  query: '', queryConfirmed: true, regionScope: 'sejong', sort: 'recommended', filters: {}, education: { universityId: '0000070', universityName: '고려대학교 세종캠퍼스' },
} });

describe('대화 입력 접근성', () => {
  beforeEach(() => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    sessionStorage.clear();
  });
  afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

  test('처리 중에도 입력창이 초점을 유지하고 중복 전송하지 않는다', async () => {
    let finish!: (value: unknown) => void;
    const fetcher = readyFetcher(new Promise(done => { finish = done; }));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    const input = screen.getByRole('textbox', { name: '대화 답변' });
    const form = input.closest('form')!;
    input.focus();
    fireEvent.change(input, { target: { value: '만 23세 재학생이고 한국 국적이에요' } });
    fireEvent.submit(form);
    expect(input).not.toBeDisabled();
    expect(input).toHaveAttribute('readonly');
    expect(input).toHaveFocus();
    fireEvent.submit(form);
    expect(fetcher).toHaveBeenCalledTimes(3);
    finish(incomeQuestion);
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(input).not.toHaveAttribute('readonly');
    expect(input).toHaveFocus();
  });

  test('IME 조합과 줄바꿈은 전송하지 않고 중지 후 늦은 응답도 버린다', async () => {
    let finish!: (value: unknown) => void;
    const fetcher = readyFetcher(new Promise(done => { finish = done; }));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    const input = screen.getByRole('textbox', {name:'대화 답변'});
    fireEvent.change(input, {target:{value:'성적만 보나요?'}});
    fireEvent.keyDown(input,{key:'Enter',isComposing:true});
    fireEvent.keyDown(input,{key:'Enter',shiftKey:true});
    expect(fetcher).toHaveBeenCalledTimes(2);
    fireEvent.keyDown(input,{key:'Enter'});
    expect(screen.getByText('성적만 보나요?')).toBeVisible();
    fireEvent.click(screen.getByRole('button',{name:'생성 중지'}));
    expect(fetcher.mock.calls[2][1].signal.aborted).toBe(true);
    finish(incomeQuestion);
    await screen.findByRole('alert');
    expect(input).toHaveValue('성적만 보나요?');
    expect(screen.queryByText('서버가 지정한 질문')).toBeNull();
    expect(screen.getByRole('region',{name:'추천 결과'})).toBeVisible();
  });

  test('새 질문이 도착하면 상태 알림 영역으로 알린다', async () => {
    const fetcher = readyFetcher(incomeQuestion);
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    fireEvent.change(screen.getByRole('textbox', { name: '대화 답변' }), { target: { value: '만 23세 재학생이고 한국 국적이에요' } });
    fireEvent.click(screen.getByRole('button', { name: '보내기' }));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(screen.getByText('서버가 지정한 질문', { selector: '[role="status"]' })).toBeInTheDocument();
  });
});
