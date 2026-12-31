from prep import *
prev=Path(r'D:\MatrixSpecialistV19Estado_NVDA_20261230')
for tag,start,end in [('DYN','2022,1,1','2026,12,28'),('ANT','2019,1,1','2021,12,31'),('HIST','2016,4,1','2018,12,31')]:
    assert sha(prev/(tag+'.datos'))==read(prev/(tag+'.sha256'))
    tape=[x[:5] for x in js(prev/(tag+'.datos'))[0]]
    assert all(m in (615,735,855) for d,m,*_ in tape)
    assert len(tape)==len(set((d,m) for d,m,*_ in tape))
    assert all(x[0]!=y[0] or y[1]-x[1]>=120 for x,y in zip(tape,tape[1:]))
    months=[y*100+j for y in range(int(start[:4]),int(end[:4])+1) for j in range(1,13) if y*100+j>=201604]
    write(tag,read('engine.src').replace('MONTHS',repr(months)).replace('INPUT_LIST',repr(tape)).replace('START_DATE',start).replace('END_DATE',end))
    print(tag,len(tape),sha(tag+'.py'))
print('protocol',sha('PROTOCOLO.md'))
