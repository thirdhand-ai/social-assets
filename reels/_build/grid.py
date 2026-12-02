from PIL import Image, ImageDraw, ImageFont
f=ImageFont.truetype('lib/m800.ttf',28)
for g,start in enumerate((4,11,18,25)):
    c=Image.new('RGB',(6*360,7*320),'white'); d=ImageDraw.Draw(c)
    for row,n in enumerate(range(start,start+7)):
        for i in range(6):
            im=Image.open(f'out/r{n}/f{i+1}.jpg').crop((0,960,1080,1920)).resize((360,320))
            x,y=i*360,row*320; c.paste(im,(x,y)); d.rectangle([x,y,x+359,y+319],outline='black',width=3)
        d.rectangle([0,row*320,64,row*320+38],fill='black'); d.text((8,row*320+3),str(n),font=f,fill='white')
    c.save(f'/tmp/grid{g+1}.png')
