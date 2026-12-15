import { useState } from 'react';

// A conditional illustration of the basic youth rate, never an award or a comparison of refund types.
export function TransitEstimate() {
  const [fare, setFare] = useState('');
  const amount = Number(fare);
  return <div className="estimate">
    <h4>청년 기본형 환급 예시</h4>
    <label>한 달간 인정되는 교통비(원)
      <input type="number" min="0" inputMode="numeric" value={fare} placeholder="예시 50000" onChange={event => setFare(event.target.value)} />
    </label>
    <output>{fare && Number.isSafeInteger(amount) && amount > 0
      ? '기본형 30% 적용 시 약 ' + Math.round(amount * 0.3).toLocaleString('ko-KR') + '원' : '교통비를 입력해 보세요.'}</output>
    <p className="chat-muted">만 19~34세, 월 15회 이상 이용을 가정한 예시예요. 실제 환급액은 인정 이용 내역과 적용 유형에 따라 달라져요.</p>
  </div>;
}
