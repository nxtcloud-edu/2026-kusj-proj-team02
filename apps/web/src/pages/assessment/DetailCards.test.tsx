import {cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach,expect,test} from 'vitest';
import {emptyChat} from './chatModel';
import {DetailCards} from './DetailCards';
import type {ChatTurn} from '../../domain/types';

afterEach(cleanup);
test('open the official attachment at a known page and expose additional cards',()=>{
  const turn:ChatTurn={kind:'results',state:emptyChat(),message:'',components:
    ['지원 자격','선발 기준','배정 인원'].map(label=>({type:'selection',label,lines:[],items:[
      {label:'해당 학기',status:'review',value:'공고 근거',location:'11쪽',method:'ocr',sourceIds:['s1'],document:'안내.pdf',url:'https://sejong.korea.ac.kr/1/download.do'}
    ]}))};
  render(<DetailCards turn={turn}/>);
  fireEvent.click(screen.getAllByText(/11쪽 보기/)[0]);
  expect(screen.getAllByRole('link')[0].getAttribute('href')).toBe('https://sejong.korea.ac.kr/1/download.do');
  fireEvent.click(screen.getByText('세부 항목 1개 더 보기'));
  expect(screen.getByRole('region',{name:'배정 인원'})).toBeTruthy();
});
