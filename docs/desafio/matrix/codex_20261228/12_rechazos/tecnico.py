from prep import *
s=read('AUD.py')
write('REG',s[:s.index('        payload=json.dumps')]+read('derivados.in'))

