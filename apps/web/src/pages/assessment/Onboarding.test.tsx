import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import * as api from '../../shared/api/client';
import { Onboarding } from './Onboarding';
import type { ChatState } from '../../domain/types';

describe('고려대 세종 기본 정보 온보딩', () => {
  afterEach(() => { cleanup(); vi.restoreAllMocks(); });
  beforeEach(() => { window.CAMPUS_FIT_CONFIG = { apiBaseUrl: 'https://api.example.test' }; });

  function fillRequired() {
    fireEvent.click(screen.getByLabelText('재학 중'));
    fireEvent.click(screen.getByLabelText('대한민국'));
    fireEvent.change(document.querySelector<HTMLInputElement>('input[type="date"]')!, { target: { value: '2000-01-01' } });
  }

  test('기본 정보 뒤 바로 대화를 시작하고 관심 질문을 미응답으로 남긴다', async () => {
    const complete = vi.fn<(state: ChatState, offline: boolean) => void>();
    render(<Onboarding busy={false} onComplete={complete} />);
    fillRequired();
    expect(screen.queryByText('현재 거주 지역')).not.toBeInTheDocument();
    expect(screen.queryByText('필요 조건 · 2/2')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: '혜택 찾기 시작' }));
    await waitFor(() => expect(complete).toHaveBeenCalledTimes(1));
    const [state, offline] = complete.mock.calls[0];
    expect(offline).toBe(false);
    expect(state.profile).toMatchObject({ age: 26, studentStatus: 'enrolled', citizenship: 'KR' });
    expect(state.profile).not.toHaveProperty('birthDate');
    expect(state).toMatchObject({ query: '', queryConfirmed: false, regionScope: 'national' });
    expect(state.education).toMatchObject({ universityId: '0000070', universityName: '고려대학교 세종캠퍼스' });
  });

  test('학과는 고정된 학교에 대한 검색 API 결과에서만 선택하고 찾는 혜택을 입력하면 확인 완료 처리한다', async () => {
    const majors = vi.spyOn(api, 'requestMajors').mockResolvedValue([{ id: 'major-1', name: '컴퓨터융합소프트웨어학과' }]);
    const complete = vi.fn<(state: ChatState, offline: boolean) => void>();
    render(<Onboarding busy={false} onComplete={complete} />);
    fireEvent.click(screen.getByText(/추천 문맥 더하기/));
    fireEvent.change(screen.getByLabelText('학과 선택'), { target: { value: '컴퓨터' } });
    await screen.findByRole('option', { name: '컴퓨터융합소프트웨어학과' });
    fireEvent.click(screen.getByRole('option', { name: '컴퓨터융합소프트웨어학과' }));
    fireEvent.change(document.querySelector<HTMLInputElement>('.onboarding-query input')!, { target: { value: '세종 월세 지원' } });
    fillRequired();
    expect(majors).toHaveBeenCalledWith('컴퓨터');
    fireEvent.click(screen.getByRole('button', { name: '혜택 찾기 시작' }));
    await waitFor(() => expect(complete).toHaveBeenCalledTimes(1));
    expect(complete.mock.calls[0][0]).toMatchObject({
      query: '세종 월세 지원', queryConfirmed: true,
      regionScope: 'national',
      education: { majorId: 'major-1', majorName: '컴퓨터융합소프트웨어학과' },
    });
  });

  test('빈 필수 정보는 한 번에 안내하고 첫 항목에 포커스를 둔다', async () => {
    render(<Onboarding busy={false} onComplete={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: '혜택 찾기 시작' }));
    expect(screen.getByRole('alert')).toHaveTextContent('현재 학적, 국적, 생년월일');
    await waitFor(() => expect(screen.getByRole('radio', { name: '재학 중' })).toHaveFocus());
  });

  test('학과 검색 연결이 없을 때 기본정보 제출을 막지 않는다', async () => {
    window.CAMPUS_FIT_CONFIG = { apiBaseUrl: '' };
    const majors = vi.spyOn(api, 'requestMajors').mockResolvedValue(null);
    const complete = vi.fn<(state: ChatState, offline: boolean) => void>();
    render(<Onboarding busy={false} onComplete={complete} />);
    fireEvent.click(screen.getByText(/추천 문맥 더하기/));
    fireEvent.change(screen.getByLabelText('학과 선택'), { target: { value: '컴퓨터' } });
    await screen.findByText(/학과 검색을 사용할 수 없어요/);
    fillRequired();
    fireEvent.click(screen.getByRole('button', { name: '혜택 찾기 시작' }));
    await waitFor(() => expect(complete).toHaveBeenCalledTimes(1));
    expect(majors).toHaveBeenCalledWith('컴퓨터');
    expect(complete.mock.calls[0][0].education).not.toHaveProperty('majorId');
  });
});
