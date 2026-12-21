"""Regenerate architecture.png with Pillow and Arial on macOS."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

im=Image.new('RGB',(2400,1680),'#f4f7fb')
d=ImageDraw.Draw(im)
navy='#142d48'
teal='#006d62'
purple='#5241b0'
gray='#435c73'
def rect(x,y,w,h,color):
    d.rounded_rectangle((2*x,2*y,2*(x+w),2*(y+h)),28,fill=color)
def text(x,y,t,size=18,c=navy,bold=False):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',2*size)
    d.text((2*x,2*y),t,font=font,fill=c,anchor='lt')
def arrow(x,y,u,v):
    d.line((x*2,y*2,u*2,v*2),fill=gray,width=5)
    dx,dy=(1,0) if u>x else (0,1)
    d.polygon([(2*u,2*v),(2*u-20*dx+11*dy,2*v-20*dy+11*dx),(2*u-20*dx-11*dy,2*v-20*dy-11*dx)],fill=gray)
def card(x,y,w,title,lines,color,bg):
    rect(x,y,w,124,bg)
    text(x+22,y+19,title,22,color,True)
    for i,t in enumerate(lines): text(x+22,y+57+i*26,t,18,gray)
text(42,30,'PRODUCTMIND AI     /     SYSTEM ARCHITECTURE',16,purple,True)
text(42,65,'How NovaTech answers a customer',36,navy,True)
card(42,132,315,'01   Customer chat',['Send an English question','and the prior chat state.'],navy,'white')
arrow(357,194,397,194)
card(397,132,360,'02   Conversation memory',['Resolve the product, order or','policy details from earlier turns.'],navy,'white')
arrow(757,194,797,194)
card(797,132,361,'03   Choose a path',['Use a tool or rule when possible.','Otherwise look up evidence.'],navy,'white')
d.line([(1954,512),(1954,574),(566,574)],fill=gray,width=5)
arrow(283,287,283,318)
arrow(977,287,977,318)
card(42,318,456,'A   Tools and rules',['Search • compare • inventory • warranty','Track orders • create local support tickets'],teal,'#d9f2eb')
card(538,318,620,'B   Document retrieval (RAG)',['Look up exact names, codes and guide sections first.','For other questions, rank ChromaDB passages by similarity.'],purple,'#eae7ff')
arrow(848,442,848,478)
card(538,478,620,'Model routing and answer checks',['Select Qwen or SmolLM2 using the question and Mac load.','Check prices and instructions against the retrieved facts.'],purple,'#eae7ff')
card(42,478,456,'Direct result',['Read the catalogue or demo records.','Return the result without generating text.'],teal,'#d9f2eb')
arrow(283,442,283,478)
for x in [283,848]:arrow(x,602,x,637)
rect(42,637,1116,68,navy)
text(67,659,'04   Reply to the customer',22,'white',True)
text(414,662,'Answer or clarification  •  source when available  •  updated chat state',18,'white')
text(43,740,'DASHBOARD',15,purple,True)
text(215,738,'Upload documents for search   /   Train and activate adapters   /   Compare model replies',18)
text(43,785,'DEPLOYMENT',15,purple,True)
text(215,783,'Native Mac app or Docker web server   →   Apple Silicon Mac for MLX, ChromaDB and Ollama',18)
im.save(Path(__file__).with_name('architecture.png'))
