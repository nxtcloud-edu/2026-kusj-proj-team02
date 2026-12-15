import { cleanup, fireEvent, render, screen, within, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import type { Profile } from '../../domain/types';
import { AppPage } from './AppPage';
import { completeOnboarding, readyState, readyTurn, readyFetcher, webResponse } from './testUtils';

function answer(value: string) {
  fireEvent.change(screen.getByRole('textbox', { name: '대화 답변' }), { target: { value } });
  fireEvent.click(screen.getByRole('button', { name: '보내기' }));
}

function question(prompt: string, field: keyof Profile, suggestedReplies: unknown[] = []) {
  return webResponse({ kind: 'question', state: readyState, message: '', question: {
    field, prompt, benefitCount: 1, canSkip: true, suggestedReplies,
  } });
}

describe('온보딩 이후 돈드림 대화 흐름', () => {
  afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
  beforeEach(() => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    sessionStorage.clear();
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });

  test('추천 결과에서 공식 신청 경로, 응답별 필터, 후속 대화를 제공한다', async () => {
    const fetcher = readyFetcher(webResponse(readyTurn));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();

    fireEvent.click(screen.getByRole('button', { name: /지원 가능.*K-패스/ }));
    const detail = screen.getByRole('dialog', { name: '혜택 상세' });
    expect(within(detail).getByRole('link', { name: '공식 신청 안내' })).toHaveAttribute('href', 'https://korea-pass.kr/');
    fireEvent.click(within(detail).getByRole('button', { name: '대화로 돌아가기' }));

    fireEvent.click(screen.getByRole('button', { name: '필터·정렬' }));
    const filter = screen.getByRole('dialog', { name: '이 답변의 필터·정렬' });
    fireEvent.click(within(filter).getByRole('button', { name: '지원 어려움' }));
    fireEvent.click(within(filter).getByRole('button', { name: '이 응답에 적용' }));
    expect(screen.queryByRole('button', { name: /지원 가능.*K-패스/ })).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: /지원 어려움.*2026 청년월세/ })).toBeInTheDocument();

    answer('교통비도 찾아줘');
    await waitFor(() => expect(screen.getAllByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' })).toHaveLength(1));
    expect(fetcher).toHaveBeenCalledTimes(3);
  });

  test('후속 질문 중에도 최근 추천을 유지하고 작은 화면용 결과 패널을 연다', async () => {
    const fetcher = readyFetcher(question('학자금 지원구간은 몇 구간인가요?', 'incomeBracket'));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    expect(screen.getByRole('region', { name: '추천 결과' })).toBeInTheDocument();
    expect(screen.getByText(/지원 어려움 \d+개 보기/)).toBeInTheDocument();
    expect(document.querySelector('.ineligible-results')).not.toHaveAttribute('open');

    answer('장학금도 찾아줘');
    await screen.findByRole('heading', { name: '학자금 지원구간은 몇 구간인가요?' });
    expect(screen.getByRole('region', { name: '추천 결과' })).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '맞춤 혜택 8개 보기' }));
    const panel = screen.getByRole('dialog', { name: '맞춤 혜택' });
    expect(panel).toBeInTheDocument();
    expect(within(panel).getAllByRole('link', { name: '공식 신청 안내' }).length).toBeGreaterThan(0);
  });

  test('모델이 생성한 자연어 응답을 후속 대화에 표시한다', async () => {
    const fetcher = readyFetcher(webResponse({
      ...readyTurn,
      message: '교통비 혜택을 조건에 맞춰 찾아볼게요.',
    }));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();

    answer('교통비 지원을 찾아줘');

    expect(await screen.findByText('교통비 혜택을 조건에 맞춰 찾아볼게요.', {selector:'.generated-answer p'})).toBeInTheDocument();
    expect(screen.getByText('추천 이유나 다른 조건을 편하게 물어보세요.')).toBeInTheDocument();
    expect(JSON.parse(fetcher.mock.calls[2][1].body).message).toBe('교통비 지원을 찾아줘');
  });

  test('모델이 만든 답변 예시는 초안만 채우고 수정 후 전송한다', async () => {
    const fetcher = readyFetcher(
      question('지원구간을 알려주세요', 'incomeBracket', [
        { label: '4구간', text: '학자금 지원구간은 4구간이에요.' },
        { label: '잘 모르겠어요', text: '잘 모르겠어요.' },
      ]),
      question('성적을 알려주세요', 'gradeScore'),
    );
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    answer('교통비 지원을 찾고 있어요');
    await screen.findByRole('heading', { name: '지원구간을 알려주세요' });

    const suggestions = screen.getByRole('group', { name: '현재 질문 예시 답변' });
    fireEvent.click(within(suggestions).getByRole('button', { name: '4구간' }));
    expect(screen.getByRole('textbox', { name: '대화 답변' })).toHaveValue('학자금 지원구간은 4구간이에요.');
    expect(fetcher).toHaveBeenCalledTimes(3);
    fireEvent.click(screen.getByRole('button', { name: '보내기' }));
    await screen.findByRole('heading', { name: '성적을 알려주세요' });
    expect(JSON.parse(fetcher.mock.calls[3][1].body).message).toBe('학자금 지원구간은 4구간이에요.');
  });

  test('서버 오류 뒤 같은 답으로 재시도하고 새 대화는 늦은 응답을 무시한다', async () => {
    const fetcher = readyFetcher(webResponse({}, 503), question('서버가 지정한 질문', 'gradeScore'));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    answer('교통비');
    await screen.findByRole('alert');
    expect(screen.getByRole('alert')).toHaveTextContent('혜택 데이터를 불러오지 못했어요');
    expect(screen.getByRole('alert')).not.toHaveTextContent('네트워크');
    fireEvent.click(screen.getByRole('button', { name: '다시 시도' }));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(fetcher.mock.calls[2][1].body).toBe(fetcher.mock.calls[3][1].body);

    let resolve!: (value: unknown) => void;
    fetcher.mockReturnValueOnce(new Promise(done => { resolve = done; }));
    answer('88');
    fireEvent.click(screen.getByRole('button', { name: '새 대화' }));
    resolve(webResponse({ ...readyTurn, kind: 'results' }));
    await waitFor(() => expect(screen.queryByRole('heading', { name: '서버가 지정한 질문' })).not.toBeInTheDocument());
    expect(screen.queryByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' })).not.toBeInTheDocument();
  });

  test('과거 대화를 읽을 때는 새 응답 뒤에도 스크롤 위치를 보존한다', async () => {
    const fetcher = readyFetcher(
      question('첫 질문', 'incomeBracket'), question('두 번째 질문', 'gradeScore'), question('세 번째 질문', 'housing'),
    );
    vi.stubGlobal('fetch', fetcher);
    const scrollIntoView = vi.spyOn(Element.prototype, 'scrollIntoView');
    render(<AppPage />);
    await completeOnboarding();
    answer('첫 답변');
    await screen.findByRole('heading', { name: '첫 질문' });
    scrollIntoView.mockClear();

    const history = document.querySelector('.conversation-history')!;
    Object.defineProperty(history, 'scrollHeight', { configurable: true, value: 1200 });
    Object.defineProperty(history, 'clientHeight', { configurable: true, value: 600 });
    Object.defineProperty(history, 'scrollTop', { configurable: true, writable: true, value: 0 });
    fireEvent.scroll(history);
    answer('두 번째 답변');
    await screen.findByRole('heading', { name: '두 번째 질문' });
    expect(scrollIntoView).not.toHaveBeenCalled();

    (history as HTMLElement).scrollTop = 590;
    fireEvent.scroll(history);
    answer('세 번째 답변');
    await screen.findByRole('heading', { name: '세 번째 질문' });
    expect(scrollIntoView).toHaveBeenCalledTimes(2);
  });

  test('네트워크 오류는 데이터베이스 503과 별도 안내를 유지한다', async () => {
    const fetcher = readyFetcher();
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    fetcher.mockImplementationOnce(() => Promise.reject(new TypeError('Failed to fetch')));
    answer('교통비');
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('추천 서버에 연결할 수 없어요');
    expect(alert).not.toHaveTextContent('혜택 데이터를 불러오지 못했어요');
  });

  test('자유 입력은 API로 보내고 확인 전에는 제안된 조건을 적용하지 않는다', async () => {
    const proposal = { ...readyState, profile: { ...readyState.profile, incomeBracket: 5 } };
    const fetcher = readyFetcher(
      webResponse({ kind: 'confirm', state: readyState, proposal, message: '조건을 확인해 주세요.' }),
      question('지원구간을 알려주세요', 'incomeBracket'),
    );
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    answer('학자금 지원구간은 5구간이야');
    await screen.findByRole('button', { name: '확인하고 적용' });
    expect(fetcher.mock.calls[2][0]).toBe('https://api.example.test/api/chat');
    expect(JSON.parse(fetcher.mock.calls[2][1].body).state.profile.incomeBracket).toBe(4);
    fireEvent.click(screen.getByRole('button', { name: '확인하고 적용' }));
    await screen.findByRole('heading', { name: '지원구간을 알려주세요' });
    expect(JSON.parse(fetcher.mock.calls[3][1].body)).toMatchObject({ action: 'confirm', state: proposal, history:expect.any(Array) });
  });

  test('모델 장애에서도 입력을 보존하고 자연어 재시도를 제공한다', async () => {
    const fallback = webResponse({ kind: 'fallback', state: readyState, message: '답변을 이해하지 못했어요.', question: {
      field: 'incomeBracket', prompt: '학자금 지원구간은 몇 구간인가요?', canSkip: true, benefitCount: 2,
    } });
    const fetcher = readyFetcher(fallback, question('서버가 지정한 질문', 'gradeScore'));
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    answer('특이한 자연어 답변');
    await screen.findByRole('button', { name: '다시 시도' });
    expect(screen.getByRole('textbox', { name: '대화 답변' })).toHaveValue('특이한 자연어 답변');
    fireEvent.click(screen.getByRole('button', { name: '다시 시도' }));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
  });

  test('이전 답을 수정하면 그 시점부터 대화를 다시 계산한다', async () => {
    const fetcher = readyFetcher(
      question('학자금 지원구간은 몇 구간인가요?', 'incomeBracket'),
      question('직전 학기 백분위 점수는 몇 점인가요?', 'gradeScore'),
      question('직전 학기 백분위 점수는 몇 점인가요?', 'gradeScore'),
    );
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    await completeOnboarding();
    answer('교통비');
    await screen.findByRole('heading', { name: '학자금 지원구간은 몇 구간인가요?' });
    answer('4');
    await screen.findByRole('heading', { name: '직전 학기 백분위 점수는 몇 점인가요?' });
    fireEvent.click(screen.getByRole('button', { name: '4 답변 수정' }));
    expect(screen.queryByRole('heading', { name: '직전 학기 백분위 점수는 몇 점인가요?' })).not.toBeInTheDocument();
    answer('모름');
    await screen.findByRole('heading', { name: '직전 학기 백분위 점수는 몇 점인가요?' });
    expect(screen.getAllByRole('heading', { name: '학자금 지원구간은 몇 구간인가요?' })).toHaveLength(1);
  });
});
