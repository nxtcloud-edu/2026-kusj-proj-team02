import {emptyChat} from "./chatModel";
import {fireEvent,render,screen} from '@testing-library/react';
import {expect,test,vi} from 'vitest';
import {AnswerReview} from './AnswerReview';

test('feedback is redacted locally, editable and copied only on demand',async()=>{
  const writeText=vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator,'clipboard',{value:{writeText},configurable:true});
  try {
    render(<AnswerReview question="학번 12345678 test@example.com 010-1111-2222" turn={{
      kind:'results',state:emptyChat(),message:'테스트',generated:true,
      research:{requested:['인원'],missing:['인원'],outsideRegion:true,sources:1,web:'empty'}
    }}/>);
    expect(screen.getByText(/공식 웹 일치 결과 없음/)).toBeTruthy();
    fireEvent.click(screen.getByText('답변이 아쉬워요'));
    fireEvent.click(screen.getByText('같은 답변 반복'));
    const preview=screen.getByRole('textbox') as HTMLTextAreaElement;
    expect(preview.value).not.toMatch(/123|@|010/);
    expect(writeText).not.toHaveBeenCalled();
    fireEvent.change(preview,{target:{value:'수정한 내용'}});
    fireEvent.click(screen.getByText('내용 복사'));
    await screen.findByText(/복사했어요/);
    expect(writeText).toHaveBeenCalledWith('수정한 내용');
  } finally { Reflect.deleteProperty(navigator,'clipboard'); }
});
