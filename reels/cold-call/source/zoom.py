import subprocess
from PIL import Image
a=Image.open('out/cold-call-frame-1.png').convert('RGB').crop((0,560,720,1240)).resize((900,850))
b=Image.open('out/cold-call-frame-7.png').convert('RGB').crop((200,1060,880,1740)).point(lambda v:min(255,int(v*1.8))).resize((850,850))
c=Image.new('RGB',(1770,850),(238,238,238)); c.paste(a,(0,0)); c.paste(b,(920,0)); c.save('out/zoom.png')
