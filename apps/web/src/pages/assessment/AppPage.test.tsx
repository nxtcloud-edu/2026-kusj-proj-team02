import { cleanup, fireEvent, render, screen, within, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, test, vi, afterEach } from 'vitest';
import { AppPage } from './AppPage';

function answer(value: string) {
  fireEvent.change(screen.getByRole('textbox', { name: '대화 답변' }), { target: { value } });
  fireEvent.click(screen.getByRole('button', { name: '보내기' }));
}
describe('돈드림 대화 흐름', () => {
  afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
  beforeEach(() => {
    window.CAMPUS_FIT_CONFIG = {};
    sessionStorage.clear();
    HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
    HTMLDialogElement.prototype.close = function () { this.removeAttribute('open'); };
  });
  test('기본 정보에서 추가 질문을 거쳐 결과와 공식 신청 경로를 보여준다', async () => {
    render(<AppPage />);
    fireEvent.click(screen.getByRole('button', { name: '재학생 · 만 23세 · 대한민국 국적' }));
    await screen.findByRole('heading', { name: '학자금 지원구간은 몇 구간인가요?' });
    answer('4');
    await screen.findByRole('heading', { name: '직전 학기 백분위 점수는 몇 점인가요?' });
    answer('88');
    await screen.findByRole('heading', { name: '주민등록 주소지가 K-패스 참여 지역인가요?' });
    answer('예');
    await screen.findByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' });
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
    await waitFor(() => expect(screen.getAllByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' })).toHaveLength(2));
    expect(screen.getAllByRole('button', { name: /지원 가능.*K-패스/ })).toHaveLength(1);
  });
  test('모델이 반환한 예시 배지는 초안만 채우고 수정 후 전송한다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    const state = { profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' }, query: '', sort: 'recommended', filters: {} };
    const fetcher = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'question', state, message: '', question: {
        field: 'incomeBracket', prompt: '지원구간을 알려주세요', benefitCount: 2, canSkip: true,
        suggestedReplies: [{ label: '4구간', text: '학자금 지원구간은 4구간이에요.' }, { label: '잘 모르겠어요', text: '잘 모르겠어요.' }],
      } }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'question', state, message: '', question: { field: 'gradeScore', prompt: '성적을 알려주세요', benefitCount: 1, canSkip: true, suggestedReplies: [] } }) });
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    answer('교통비 지원을 찾고 있어요');
    await screen.findByRole('heading', { name: '지원구간을 알려주세요' });
    const suggestions = screen.getByRole('group', { name: '현재 질문 예시 답변' });
    expect(screen.queryByRole('button', { name: '예' })).not.toBeInTheDocument();
    fireEvent.click(within(suggestions).getByRole('button', { name: '4구간' }));
    expect(screen.getByRole('textbox', { name: '대화 답변' })).toHaveValue('학자금 지원구간은 4구간이에요.');
    expect(fetcher).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: '보내기' }));
    await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
    expect(JSON.parse(fetcher.mock.calls[1][1].body).message).toBe('학자금 지원구간은 4구간이에요.');
  });  test('서버 오류 뒤 같은 답으로 재시도하고 새 대화는 늦은 응답을 무시한다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    const state = { profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' }, query: '', sort: 'recommended', filters: {} };
    const fetcher = vi.fn().mockResolvedValueOnce({ ok: false, status: 503 }).mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'question', state, message: '', question: { field: 'gradeScore', prompt: '서버가 지정한 질문', benefitCount: 1, canSkip: true } }) });
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    fireEvent.click(screen.getByRole('button', { name: '재학생 · 만 23세 · 대한민국 국적' }));
    await screen.findByRole('alert');
    expect(screen.getByRole('alert')).toHaveTextContent('혜택 데이터를 불러오지 못했어요');
    expect(screen.getByRole('alert')).not.toHaveTextContent('네트워크');
    fireEvent.click(screen.getByRole('button', { name: '다시 시도' }));
    await screen.findByRole('heading', { name: '서버가 지정한 질문' });
    expect(fetcher.mock.calls[0][1].body).toBe(fetcher.mock.calls[1][1].body);
    let resolve!: (value: unknown) => void;
    fetcher.mockReturnValueOnce(new Promise(done => { resolve = done; }));
    answer('88');
    fireEvent.click(screen.getByRole('button', { name: '새 대화' }));
    resolve({ ok: true, json: async () => ({ kind: 'results', state, message: '', recommendation: { results: [] } }) });
    await waitFor(() => expect(screen.queryByRole('heading', { name: '서버가 지정한 질문' })).not.toBeInTheDocument());
    expect(screen.queryByRole('heading', { name: '조건에 맞춰 혜택을 확인했어요' })).not.toBeInTheDocument();
  });

  test('과거 대화를 읽을 때는 새 응답 뒤에도 스크롤 위치를 보존한다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    const state = { profile: {}, query: '', sort: 'recommended', filters: {} };
    const response = (prompt: string) => ({ ok: true, json: async () => ({ kind: 'question', state, message: '', question: {
      field: 'studentStatus', prompt, benefitCount: 1, canSkip: false,
    } }) });
    const fetcher = vi.fn().mockResolvedValueOnce(response('첫 질문'))
      .mockResolvedValueOnce(response('두 번째 질문')).mockResolvedValueOnce(response('세 번째 질문'));
    vi.stubGlobal('fetch', fetcher);
    const scrollIntoView = vi.spyOn(Element.prototype, 'scrollIntoView');
    render(<AppPage />);
    answer('첫 답변');
    await screen.findByRole('heading', { name: '첫 질문' });
    expect(scrollIntoView).toHaveBeenCalledTimes(1);

    const history = document.querySelector('.conversation-history')!;
    Object.defineProperty(history, 'scrollHeight', { configurable: true, value: 1200 });
    Object.defineProperty(history, 'clientHeight', { configurable: true, value: 600 });
    Object.defineProperty(history, 'scrollTop', { configurable: true, writable: true, value: 0 });
    fireEvent.scroll(history);
    answer('두 번째 답변');
    await screen.findByRole('heading', { name: '두 번째 질문' });
    expect(scrollIntoView).toHaveBeenCalledTimes(1);

    (history as HTMLElement).scrollTop = 590;
    fireEvent.scroll(history);
    answer('세 번째 답변');
    await screen.findByRole('heading', { name: '세 번째 질문' });
    expect(scrollIntoView).toHaveBeenCalledTimes(2);
  });

  test('네트워크 오류는 데이터베이스 503과 별도 안내를 유지한다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    vi.stubGlobal('fetch', vi.fn().mockRejectedValueOnce(new TypeError('Failed to fetch')));
    render(<AppPage />);
    answer('재학생 · 만 23세 · 대한민국 국적');
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('추천 서버에 연결할 수 없어요');
    expect(alert).not.toHaveTextContent('혜택 데이터를 불러오지 못했어요');
  });

  test('자유 입력을 서버로 보내고 확인 전에는 추출 조건을 적용하지 않는다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    const state = { profile: {}, query: '', sort: 'recommended', filters: {} };
    const proposal = { ...state, profile: { age: 23, studentStatus: 'enrolled', citizenship: 'KR' } };
    const fetcher = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'confirm', state, proposal, message: '조건을 확인해 주세요.' }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'question', state: proposal, message: '', question: { field: 'incomeBracket', prompt: '지원구간을 알려주세요', benefitCount: 2, canSkip: true } }) });
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />);
    answer('한국 국적이고 재학 중인데 만 23세야');
    await screen.findByRole('button', { name: '확인하고 적용' });
    expect(fetcher.mock.calls[0][0]).toBe('https://api.example.test/api/chat');
    expect(JSON.parse(fetcher.mock.calls[0][1].body).state.profile).toEqual({});
    fireEvent.click(screen.getByRole('button', { name: '확인하고 적용' }));
    await screen.findByRole('heading', { name: '지원구간을 알려주세요' });
    expect(JSON.parse(fetcher.mock.calls[1][1].body)).toEqual({ action: 'confirm', state: proposal });
  });

  test('모델 장애에서도 입력을 보존하고 자연어 재시도를 제공한다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' };
    const state = { profile: {}, query: '', sort: 'recommended', filters: {} };
    const fetcher = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'fallback', state, message: '선택형으로 계속하세요', question: { field: 'studentStatus', prompt: '학적', canSkip: true, benefitCount: 0 } }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ kind: 'question', state: { ...state, profile: { studentStatus: 'enrolled' } }, message: '', question: { field: 'age', prompt: '만 나이는 몇 세인가요?', canSkip: false, benefitCount: 0 } }) });
    vi.stubGlobal('fetch', fetcher);
    render(<AppPage />); answer('재학 중이에요');
    await screen.findByRole('button', { name: '자연어 이해 다시 시도' });
    expect(screen.getByRole('textbox', { name: '대화 답변' })).toHaveValue('재학 중이에요');
    fireEvent.click(screen.getByRole('button', { name: '자연어 이해 다시 시도' }));
    await screen.findByRole('heading', { name: '만 나이는 몇 세인가요?' });
    expect(screen.queryByRole('spinbutton', { name: '만 나이' })).not.toBeInTheDocument();
  });
  test('이전 답 수정 시 누적 조건을 이전 시점으로 복원한다', async () => {
    render(<AppPage />);
    fireEvent.click(screen.getByRole('button', { name: '재학생 · 만 23세 · 대한민국 국적' }));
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
