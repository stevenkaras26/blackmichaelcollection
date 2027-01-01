#!/usr/bin/env python3
"""Dependency-free static site builder. Edit content/*.json, then run this file."""
import json, shutil, re, html
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse, quote
R=Path(__file__).resolve().parents[1]; D=R/'dist'
load=lambda name: json.loads((R/'content'/f'{name}.json').read_text())
S=load('site'); PRODUCTS=load('products'); EVENTS=load('events'); POSTS=load('posts')
E=lambda s: html.escape(str(s),quote=True)
PREVIEW=S.get('preview',True); BASE=S.get('siteUrl','').rstrip('/')
SHIPPING_ENDPOINT=S.get('shippingFormEndpoint','')
SHIPPING_ENABLED=bool(SHIPPING_ENDPOINT) and S.get('shippingCheckoutEnabled',False)
CATS={'minerals':'Mineral Specimens','gemstones':'Cut Gems','jewelry':'Fine Jewelry','wholesale':'Wholesale Parcels'}
PHOTOS={'blue','purple','pale','green','long','pendant'}
def url_ok(u): return bool(u and urlparse(u).scheme=='https' and urlparse(u).netloc)
def slug_ok(v): return bool(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',v))
def validate():
 if SHIPPING_ENDPOINT and not re.fullmatch(r'https://formspree\.io/f/[A-Za-z0-9]+',SHIPPING_ENDPOINT): raise ValueError('Configure a valid Formspree shipping form endpoint.')
 if not PREVIEW and not url_ok(BASE): raise ValueError('Set siteUrl to your public HTTPS domain before disabling preview.')
 for group in [PRODUCTS,POSTS,EVENTS]:
  seen=set()
  for item in group:
   if not slug_ok(item['slug']) or item['slug'] in seen: raise ValueError('Every entry needs a unique lowercase slug with hyphens.')
   seen.add(item['slug'])
 for image in S.get('editorialImages',{}).values():
  path=Path(image)
  if path.is_absolute() or '..' in path.parts or not str(path).startswith('assets/') or not (R/path).is_file(): raise ValueError('Editorial image must be a real relative file inside assets/')
 for p in PRODUCTS:
  if p['category'] not in CATS or p['status'] not in ['preview','available','sold']: raise ValueError('Invalid product category or status')
  if p.get('checkoutUrl') and not url_ok(p['checkoutUrl']): raise ValueError('Checkout URLs must use HTTPS')
  if p.get('instagramUrl') and (not url_ok(p['instagramUrl']) or urlparse(p['instagramUrl']).hostname not in ('www.instagram.com','instagram.com')): raise ValueError('Instagram post URLs must use HTTPS on Instagram')
  for media_key, extensions in [('video',('.mp4',)),('videoPoster',('.jpg','.jpeg','.png','.webp'))]:
   if p.get(media_key):
    media_path=Path(p[media_key])
    if media_path.is_absolute() or '..' in media_path.parts or not str(media_path).startswith('assets/') or media_path.suffix.lower() not in extensions or not (R/media_path).is_file(): raise ValueError('Product video and poster must be supported relative files in assets/')
  if p.get('price') is not None and (isinstance(p['price'],bool) or not isinstance(p['price'],(int,float)) or p['price']<=0): raise ValueError('Prices must be positive numbers or null')
  if p.get('checkoutUrl') and p.get('price') is None: raise ValueError('Add a price before adding checkout')
  if p.get('acceptsOffers') and (p.get('price') is not None or p.get('checkoutUrl')): raise ValueError('Offer-only listings cannot have a fixed price or checkout URL')
  if p.get('image'):
   path=Path(p['image'])
   if path.is_absolute() or '..' in path.parts or not (R/path).is_file(): raise ValueError('Product image must be a real relative file in assets/')
   if not str(path).startswith('assets/'): raise ValueError('Keep images in assets/')
  elif p.get('photo') and p.get('photo') not in PHOTOS: raise ValueError('Unknown preview photo')
  if not PREVIEW and p['status']!='preview':
   if not p.get('image'): raise ValueError('Live products need original product photos; replace screenshot previews.')
   if any('to be' in str(v).lower() for v in p.get('details',{}).values()): raise ValueError('Confirm product details before launch')
 for post in POSTS:
  datetime.strptime(post['date'],'%Y-%m-%d')
  for source in post.get('sources',[]):
   if not url_ok(source['url']): raise ValueError('Article sources must use HTTPS')
 for event in EVENTS:
  start=datetime.fromisoformat(event['start']); end=datetime.fromisoformat(event['end'])
  if not start.tzinfo or not end.tzinfo or end<=start: raise ValueError('Event times need UTC offsets and an end after the start')
  if event.get('url') and not url_ok(event['url']): raise ValueError('Event links must use HTTPS')
validate()
if D.exists(): shutil.rmtree(D)
D.mkdir();shutil.copytree(R/'assets',D/'assets');shutil.copytree(R/'content',D/'content')
PRODUCTS=[p for p in PRODUCTS if PREVIEW or p['status']!='preview']
DISPLAY_PREVIEW=PREVIEW and any(p['status']=='preview' for p in PRODUCTS)
PAGES=[]
MARK='<svg viewBox="0 0 48 64" fill="none" aria-hidden="true"><path d="M14 3h20l11 15v28L34 61H14L3 46V18Z M14 3l5 15h10l5-15M3 18h42M3 46h42M14 61l5-15h10l5 15M19 18v28M29 18v28M3 18l16 28M45 18 29 46M3 46l16-28M45 46 29 18" stroke="currentColor" stroke-width="1.2"/></svg>'
def brand(): return f'<a class="brand" href="index.html" aria-label="Black Michael Collection home">{MARK}<span class="brand-text">BLACK MICHAEL<small>COLLECTION</small></span></a>'
def photo(p,cls=''):
 if p.get('imageFit')=='contain': cls=(cls+' photo-contain').strip()
 if p.get('slug') and not p.get('image') and not p.get('photo'): return '<div class="photo missing '+E(cls)+'" role="img" aria-label="Photo not available">Photo not available</div>'
 if not p.get('image') and S.get('editorialImages',{}).get(p.get('photo')): p={**p,'image':S['editorialImages'][p['photo']]}
 if p.get('image'): return f'<img class="photo real {cls}" src="{E(p["image"])}" alt="{E(p.get("alt",p["name"]))}" loading="lazy" width="600" height="800">'
 return f'<div class="photo {E(p.get("photo","blue"))} {cls}" role="img" aria-label="{E(p.get("alt","Collection reference photograph"))}"></div>'
def pic(which):
 if which=='mineral-category':
  image=S.get('editorialImages',{}).get(which)
  if image: return f'<img class="photo real photo-contain" src="{E(image)}" alt="Purple-tipped clear crystals on a display base" loading="lazy" width="1536" height="1404" style="height:auto">'
  return photo({'photo':'purple'})
 if which=='jewelry-category':
  image=S.get('editorialImages',{}).get(which)
  if image: return f'<img class="photo real photo-contain" src="{E(image)}" alt="Sterling silver and turquoise cuff by Eunice Claw" loading="lazy" width="1536" height="1024" style="height:auto">'
  return photo({'photo':'pendant'})
 if which=='gem-category':
  image=S.get('editorialImages',{}).get(which)
  if image: return f'<img class="photo real photo-contain" src="{E(image)}" alt="Oval green tsavorite in a white gemstone display box" loading="lazy" width="1254" height="1254" style="height:auto">'
  return photo({'photo':'green'})
 return photo({'photo':which})
def link(href,label,style='button'):return f'<a class="{style}" href="{E(href)}">{label} <span aria-hidden="true">↗</span></a>'
def intro(kicker,title,desc):return f'<div class="intro"><p class="eyebrow">{kicker}</p><h1>{title}</h1><p>{desc}</p></div>'
def note():return '<p class="note">Collection preview · Images are drawn from our supplied Instagram reference. These are examples of the collection, not confirmed live listings. Ask us about current availability.</p>' if DISPLAY_PREVIEW else ''
SHIPPING_LABEL = '<p class="status">Free shipping</p>'
def card(p,i=0):
 amount=f'${p["price"]:,.2f} USD' if p.get('price') else 'Details on request'
 if p.get('acceptsOffers') and p['status']=='available': amount=E(p.get('offerLabel','Accepting offers'))
 status={'preview':'Collection preview','sold':'Sold','available':'Available'}[p['status']]
 return f'<article class="card" data-product data-name="{E(p["name"].lower())}" data-category="{p["category"]}" data-price="{p.get("price") or 1e15}" data-order="{i}"><a class="image-link" href="product-{p["slug"]}.html">{photo(p)}<span class="arrow" aria-hidden="true">↗</span></a><div class="meta"><span>{CATS[p["category"]]}</span><span>{status}</span></div><h3><a href="product-{p["slug"]}.html">{E(p["name"])}</a></h3><p class="price">{amount if p["status"]!="preview" else "Explore the piece"}</p>{SHIPPING_LABEL}</article>'
def jcard(p):return f'<article class="journal-card"><p class="eyebrow">{E(p["category"])}</p><h3><a href="journal-{p["slug"]}.html">{E(p["title"])}</a></h3><p>{E(p["description"])}</p>{link("journal-"+p["slug"]+".html","Read the story","textlink")}</article>'
def page(file,title,description,body,active='',schema=None,noindex=False,extra_head=''):
 nav=''.join(f'<a href="{p}.html"'+(' aria-current="page"' if active==p else '')+f'>{label}</a>' for p,label in [('minerals','Mineral Specimens'),('gemstones','Cut Gems'),('jewelry','Fine Jewelry'),('wholesale','Wholesale Parcels'),('events','Events'),('journal','Journal'),('contact','Contact Us')])
 canonical=f'<link rel="canonical" href="{E(BASE+"/"+file)}"><meta property="og:url" content="{E(BASE+"/"+file)}">' if BASE else ''
 robots='noindex, nofollow' if PREVIEW or noindex else 'index, follow'
 mineral_page=file=='minerals.html' or file.startswith('minerals-')
 css_version='monochrome-20261222-mineral-sizes' if mineral_page else 'monochrome-20261222'
 js_version='?v=mineral-sizes' if mineral_page else ('?v=offers' if file=='contact.html' else '')
 schema=schema or {'@type':'WebPage','name':title,'description':description}
 schema={'@context':'https://schema.org',**schema}
 structured=json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')
 out=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{E(title)} | Black Michael Collection</title><meta name="description" content="{E(description)}"><meta name="robots" content="{robots}">{canonical}<meta property="og:title" content="{E(title)} | Black Michael Collection"><meta property="og:description" content="{E(description)}"><meta property="og:type" content="{'article' if schema.get('@type')=='BlogPosting' else 'website'}"><meta name="theme-color" content="#000000"><link rel="icon" href="assets/favicon.svg?v=monochrome-20261222" type="image/svg+xml"><link rel="stylesheet" href="assets/site.css?v={css_version}"><script src="assets/site.js{js_version}" defer></script>{extra_head}<script type="application/ld+json">{structured}</script></head><body><a class="skip" href="#main">Skip to content</a><div class="topline">Mineral Specimens · Cut Gems · Fine Jewelry · Wholesale Parcels</div><header class="header"><div class="wrap navwrap">{brand()}<button class="menu-toggle" aria-controls="mainnav" aria-expanded="false">Menu</button><nav id="mainnav" class="mainnav" aria-label="Main navigation">{nav}</nav></div></header><main id="main">{body}</main><footer class="footer"><div class="wrap"><div class="footer-grid"><div>{brand()}<p>Natural character. Considered selection.<br>Raw gems, mineral specimens, finished jewelry and wholesale parcels.</p><p>{E(S['location'])}</p></div><div><h3>Explore</h3><a href="minerals.html">Mineral Specimens</a><a href="gemstones.html">Cut Gems</a><a href="jewelry.html">Fine Jewelry</a><a href="wholesale.html">Wholesale Parcels</a><a href="events.html">Upcoming events</a><a href="journal.html">The journal</a></div><div><h3>Connect</h3><a href="contact.html">Contact us</a><a href="{E(S['instagram'])}" target="_blank" rel="noopener">Instagram ↗</a><a href="faq.html">Questions & answers</a><a href="policies.html">Shipping & policies</a></div></div><div class="footer-bottom"><span>© {datetime.now().year} Black Michael Collection</span><span>{'Design preview · Product availability and terms to be confirmed' if DISPLAY_PREVIEW else 'Selected for their individual character.'}</span></div></div></footer></body></html>'''
 (D/file).write_text(out);PAGES.append((file,noindex))
# Home
categories=''.join(f'<article class="category-card"><a href="{cat}.html">{pic(img)}<h3>{label}<span aria-hidden="true">↗</span></h3></a><p>{copy}</p></article>' for cat,label,img,copy in [('minerals','Mineral Specimens','mineral-category','Natural forms. Distinctive character. Pieces to collect.'),('gemstones','Cut Gems','gem-category','A world of color, waiting to be discovered.'),('jewelry','Fine Jewelry','jewelry-category','The beauty of a stone, made wearable.'),('wholesale','Wholesale Parcels','purple','Curated mineral and gem parcels for dealers and collectors.')])
body=f'''<section class="hero" id="our-story"><div class="wrap hero-grid"><div class="hero-copy hero-story-copy"><p class="eyebrow">Black Michael Collection</p><h1>The Pursuit of <em>Symmetry</em></h1><div class="story-prose"><p>When humans observe an object, there are many metrics that subconsciously pass through our minds in the split second we lay eyes on it. One of the main ones is symmetry.</p><p>We are taught that, in nature, true symmetry is very rare—almost unattainable. Every mineral collector worth his salt spends his whole life chasing that impossibility.</p><p>This collection is the journey of a boy who started chasing the beauty of the natural world and hasn’t stopped yet.</p><p class="story-signature"><strong>Steven A Karas</strong><br>Curator and owner of Black Michael Collection</p></div><div class="actions">{link('shop.html','Explore the collection','button light')}</div></div><div class="hero-art"><img class="photo real photo-contain" src="assets/homepage-fluorite.webp" alt="Blue-green fluorite crystals on sparkling quartz" width="1254" height="1254" style="height:auto;aspect-ratio:254/338;object-fit:contain;background:#000"><span class="caption">A closer look / From the collection</span><span class="vertical">The beauty is in the details</span></div></div></section><div class="wrap"><div class="value-strip"><span>Direct & reputable sourcing</span><span>Raw beauty to finished jewelry</span><span>Based in Salt Lake City, Utah</span></div><section class="section"><div class="section-head"><div><p class="eyebrow">Explore the collection</p><h2>For Those Who See Beyond the Stone.</h2><p class="collection-lede">An exploration of nature’s artistry through carefully selected mineral specimens, gemstones and fine jewelry.</p></div>{link('shop.html','View all pieces','textlink')}</div><div class="grid">{categories}</div></section></div><section class="tinted section" id="the-black-michael-approach"><div class="wrap split"><div><img class="photo real" src="assets/black-michael-collection-show.webp" alt="Black Michael Collection display at a gem and mineral show" width="1152" height="1536" loading="lazy" style="height:auto;aspect-ratio:3/4;max-height:none;object-fit:contain"></div><div class="copy"><p class="eyebrow">The Black Michael Approach</p><h2>One of One... One at a Time</h2><p>When I first began building my collection, it started much like any other hobbyist’s—sourcing individual mineral specimens and finished jewelry at shows and through online vendors.</p><p>As my shelves began to fill with tourmaline and quartz, I made an effort to connect with fellow collectors and dealers, both at local shows and within online communities. As those relationships grew, so did my opportunities to acquire larger parcels of material.</p><p>My approach gradually evolved from simply collecting to buying and selling, though I remained a collector first. Before offering any material for sale, I would carefully select the most aesthetically exceptional specimens for my personal collection.</p><p>I soon realized that many of the great collections in the industry had been built in much the same way. By hand-selecting the finest individual pieces and selling the remainder, I was able to fund and curate the collection I present to you today.</p><p>Every specimen is one of a kind, and every great collection is built one piece at a time.</p><p>Join me on this journey as I continue the pursuit of symmetry.</p><p><em>— Steven A. Karas, Curator and Owner of Black Michael Collection</em></p></div></div></section><section class="wrap section"><div class="section-head"><div><p class="eyebrow">From the collection</p><h2>Worth a closer look.</h2></div>{link('shop.html','Explore all','textlink')}</div>{note()}<div class="grid four">{''.join(card(p,i) for i,p in enumerate(PRODUCTS) if p.get('featured'))}</div></section><section class="band"><div class="wrap"><div><p class="eyebrow" style="color:#c7c7c7">Beyond the screen</p><h2>Meet us in person.</h2><p>Explore the collection and talk stones at our next vendor event.</p></div>{link('events.html','Find upcoming events','button light')}</div></section><section class="wrap section"><div class="section-head"><div><p class="eyebrow">The journal</p><h2>For the curious collector.</h2></div>{link('journal.html','All stories','textlink')}</div><div class="grid">{''.join(jcard(p) for p in POSTS[:3])}</div></section>'''
page('index.html','Gems, Mineral Specimens & Fine Jewelry',S['description'],body,schema={'@type':'Organization','name':S['name'],'description':S['description'],'sameAs':[S['instagram']],**({'url':BASE} if BASE else {})})
# Mineral size subcollections use the owner-assigned Size field, not inferred dimensions.
MINERAL_SIZES = [('miniature','Miniature'),('small-cabinet','Small Cabinet'),('medium-cabinet','Medium Cabinet'),('large-cabinet','Large Cabinet')]
def mineral_size(p): return str(p.get('details',{}).get('Size','')).strip().casefold()
def mineral_size_page(selected, collection_tabs, size_slug='', size_label=''):
 size_tabs = ''.join(f'<a href="minerals{("-"+key) if key else ""}.html"'+(' aria-current="page"' if key==size_slug else '')+f'>{label}</a>' for key,label in [('', 'All sizes'),*MINERAL_SIZES])
 title = f'{size_label} Mineral Specimens' if size_label else 'Mineral Specimens'
 description = f'Explore {size_label.lower()} mineral specimens from Black Michael Collection.' if size_label else 'Color, crystal form and natural character. Explore the mineral side of Black Michael Collection.'
 visible = [p for p in selected if not size_label or mineral_size(p)==size_label.casefold()]
 header = f'<div class="wrap">{intro("Explore",title,description)}<nav class="filter-tabs" aria-label="Collections">{collection_tabs}</nav><nav class="filter-tabs mineral-size-tabs" aria-label="Mineral specimen sizes">{size_tabs}</nav>{note()}'
 if not visible:
  message = f'No {size_label.lower()} specimens currently available.' if size_label else 'No mineral specimens currently available.'
  body = header + f'<p class="mineral-size-empty">{message}</p></div>'
 else:
  tools = '<div class="tools"><div class="field"><label for="search">Search the collection</label><input type="search" id="search" placeholder="Search by name…"></div><div class="field"><label for="sort">Sort by</label><select id="sort"><option value="featured">Collection order</option><option value="name">Name A–Z</option><option value="price">Price: low to high</option></select></div></div>'
  if size_label:
   listings = f'<div class="grid mineral-size-grid">{"".join(card(p,i) for i,p in enumerate(visible))}</div>'
  else:
   groups = [(key,label,[p for p in visible if mineral_size(p)==label.casefold()]) for key,label in MINERAL_SIZES]
   # Keep future unclassified specimens visible in All sizes until the owner assigns one.
   known = {label.casefold() for _,label in MINERAL_SIZES}
   other = [p for p in visible if mineral_size(p) not in known]
   if other: groups.append(('other','Other specimens',other))
   listings = ''
   for key,label,items in groups:
    count = f'{len(items)} {"specimen" if len(items)==1 else "specimens"}'
    grid = f'<div class="grid">{"".join(card(p,i) for i,p in enumerate(items))}</div>' if items else f'<p class="mineral-size-empty">No {label.lower()} specimens currently available.</p>'
    listings += f'<section class="mineral-size-group" data-mineral-size-group aria-labelledby="size-{key}"><div class="section-head"><h2 id="size-{key}">{label}</h2><span class="status">{count}</span></div>{grid}</section>'
  body = header+tools+f'<p id="result-count" class="results" aria-live="polite">{len(visible)} {"piece" if len(visible)==1 else "pieces"}</p>{listings}<div id="no-results" class="empty" hidden><h2>No pieces found.</h2><p>Try another name.</p><button id="reset-search" class="button">Clear filters</button></div><noscript><p>All pieces are listed above. Search and sorting require JavaScript.</p></noscript></div>'
 page(f'minerals{("-"+size_slug) if size_slug else ""}.html',title,description,body,'minerals')

# Collection landing pages, all with pre-rendered cards
for category in ['',*CATS]:
 title=CATS.get(category,'The collection')
 desc={'minerals':'Color, crystal form and natural character. Explore the mineral side of Black Michael Collection.','gemstones':'Explore cut gems and get to know the details behind each piece.','jewelry':'Distinctive stones, finished as jewelry. Discover the wearable side of the collection.','wholesale':'Curated wholesale parcels of mineral specimens and cut gems for dealers, retailers and serious collectors.'}.get(category,'Mineral specimens, cut gems, fine jewelry and wholesale parcels. Find the pieces that speak to you.')
 selected=[p for p in PRODUCTS if not category or p['category']==category]
 tabs=''.join(f'<a href="{c or "shop"}.html"'+(' aria-current="page"' if c==category else '')+f'>{l}</a>' for c,l in [('', 'All pieces'),*CATS.items()])
 if category=='minerals':
  mineral_size_page(selected,tabs)
  for key,label in MINERAL_SIZES: mineral_size_page(selected,tabs,key,label)
  continue
 options=''.join(f'<option value="{k}">{v}</option>' for k,v in CATS.items() if not category or k==category)
 body=f'<div class="wrap">{intro("Explore",title,desc)}<nav class="filter-tabs" aria-label="Collections">{tabs}</nav>{note()}<div class="tools"><div class="field"><label for="search">Search the collection</label><input type="search" id="search" placeholder="Search by name…"></div><div class="field"><label for="category">Category</label><select id="category"><option value="">All in this collection</option>{options}</select></div><div class="field"><label for="sort">Sort by</label><select id="sort"><option value="featured">Collection order</option><option value="name">Name A–Z</option><option value="price">Price: low to high</option></select></div></div><p id="result-count" class="results" aria-live="polite">{len(selected)} pieces</p><div class="grid" style="padding-bottom:65px">{"".join(card(p,i) for i,p in enumerate(selected))}</div><div id="no-results" class="empty" hidden><h2>No pieces found.</h2><p>Try another name or category.</p><button id="reset-search" class="button">Clear filters</button></div><noscript><p>All pieces are listed above. Search and sorting require JavaScript.</p></noscript></div>'
 if category=='wholesale' and not selected:
  body=f'<div class="wrap">{intro("For the trade & serious collectors","Wholesale Parcels","Curated groupings of mineral specimens and cut gems for dealers, retailers and collectors looking to build out a thoughtful selection.")}<nav class="filter-tabs" aria-label="Collections">{tabs}</nav><section class="section split" style="padding-top:20px"><div>{pic("purple")}</div><div class="copy"><p class="eyebrow">Trade inquiries welcome</p><h2>Build a parcel<br>with purpose.</h2><p>Wholesale parcels are intended for buyers interested in multiple pieces or curated groupings. Availability, contents, quantities and pricing will vary by parcel.</p><p>Contact us with the types of material you are seeking, your preferred quantity and any budget or locality requirements. We can discuss current availability and provide details before any purchase.</p>{link("contact.html?subject=Wholesale%20parcel%20inquiry","Inquire about wholesale")}</div></section><section class="section"><div class="section-head"><div><p class="eyebrow">Current availability</p><h2>Wholesale listings coming soon.</h2></div></div><p>We are preparing parcel listings. Please contact us directly for current offerings and trade inquiries.</p></section></div>'
 page((category or 'shop')+'.html',title,desc,body,category)
for p in PRODUCTS:
 ispreview=p['status']=='preview'; specimen_no=p.get('details',{}).get('Specimen no.'); inquiry='contact.html?piece='+quote(p['name'] + (f' (specimen #{specimen_no})' if specimen_no else ''))
 cta=link(inquiry,'Ask about this piece')
 if p.get('acceptsOffers') and p['status']=='available': cta=link(inquiry+'&offer=1','Make an offer')
 if p['status']=='available' and p.get('checkoutUrl'):
  if SHIPPING_ENABLED:
   cta=link('shipping.html?piece='+quote(p['slug']),'Buy securely')+'<p class="status">Enter shipping information before continuing to Clover.</p>'
  else:
   cta=link(p['checkoutUrl'],'Buy securely')+'<p class="status">Checkout is handled by our payment provider. Confirm delivery and purchase terms before paying.</p>'
 if p['status']=='sold': cta='<p class="note">This piece has sold.</p>'+link('contact.html','Ask about similar pieces')
 table=''.join(f'<tr><th scope="row">{E(k)}</th><td>{E(v)}</td></tr>' for k,v in p.get('details',{}).items())
 gallery_fit=' photo-contain' if p.get('imageFit')=='contain' else ''
 gallery=''.join(f'<img class="photo real{gallery_fit}" src="{E(image)}" alt="{E(p["name"])} alternate view" loading="lazy" width="600" height="800">' for image in p.get('additionalImages',[]))
 video_poster=f' poster="{E(p["videoPoster"])}"' if p.get('videoPoster') else ''
 video_html=f'<figure style="margin:24px 0 0"><figcaption class="eyebrow" style="margin-bottom:12px">Ring video</figcaption><video controls playsinline preload="metadata"{video_poster} aria-label="{E(p["name"])} video" width="540" height="960" style="display:block;width:100%;height:auto;max-height:720px;object-fit:contain;background:#000" src="{E(p["video"])}"><a href="{E(p["video"])}">Open video</a></video></figure>' if p.get('video') else ''
 instagram_label='View original Instagram post' if p.get('video') else 'View original Instagram post and video'
 instagram_link=f'<p class="status"><a href="{E(p["instagramUrl"])}" target="_blank" rel="noopener">{instagram_label} ↗</a></p>' if p.get('instagramUrl') else '' 
 body=f'<div class="wrap"><nav class="breadcrumbs" aria-label="Breadcrumb"><a href="shop.html">Collection</a> / <a href="{p["category"]}.html">{CATS[p["category"]]}</a> / {E(p["name"])}</nav><div class="detail"><div>{photo(p)}{gallery}{video_html}<p class="status">{"Reference image from the supplied Instagram screenshot. Original photography will replace this preview." if ispreview else E(p.get("imageNote","Contact us for additional views or details."))}</p></div><div><p class="eyebrow">{CATS[p["category"]]}</p><h1>{E(p["name"])}</h1><p class="description">{E(p["description"])}</p><p>{"Collection preview" if ispreview else (f"${p["price"]:,.2f} USD" if p.get("price") else ("Accepting offers through inquiry" if p.get("acceptsOffers") and p["status"]=="available" else "Price on request"))}</p>{SHIPPING_LABEL}{note() if ispreview else ""}<table class="details"><caption class="eyebrow" style="text-align:left">Piece details</caption>{table}</table>{cta}{instagram_link}<p class="status"><a href="policies.html">Shipping & purchase information</a></p></div></div></div>'
 schema={'@type':'WebPage','name':p['name']}
 if not ispreview:
  schema={'@type':'Product','name':p['name'],'description':p['description'],'sku':p['slug'],'brand':{'@type':'Brand','name':S['name']},'image':BASE+'/'+p['image'] if BASE and p.get('image') else p.get('image','')}
  if p.get('price') and BASE: schema['offers']={'@type':'Offer','price':p['price'],'priceCurrency':'USD','url':BASE+'/product-'+p['slug']+'.html','availability':'https://schema.org/'+('OutOfStock' if p['status']=='sold' else 'InStock')}
 page('product-'+p['slug']+'.html',p['name'],p['description'],body,'shop',schema,ispreview)
# Legacy About URL redirects to the signed story on the homepage.
(D/'about.html').write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>The Pursuit of Symmetry | Black Michael Collection</title><meta name="description" content="Read the story of Black Michael Collection on our homepage."><meta name="robots" content="noindex, follow"><meta http-equiv="refresh" content="0;url=index.html#our-story"><script type="application/ld+json">{"@context":"https://schema.org","@type":"WebPage","name":"The Pursuit of Symmetry"}</script></head><body><main><h1>The Pursuit of Symmetry</h1><p><a href="index.html#our-story">Read our story on the homepage.</a></p></main></body></html>
''')
# Events + individual pages, schema only for real supplied entries
now=datetime.now().astimezone(); upcoming=sorted([v for v in EVENTS if datetime.fromisoformat(v['end'])>=now],key=lambda v:v['start']);past=sorted([v for v in EVENTS if datetime.fromisoformat(v['end'])<now],key=lambda v:v['start'],reverse=True)
def event_card(v):
 dt=datetime.fromisoformat(v['start']);return f'<article class="event"><div class="event-date">{dt.strftime("%b")}<br>{dt.day}</div><div><p class="eyebrow">{E(v["city"])}</p><h3><a href="event-{v["slug"]}.html">{E(v["name"])}</a></h3><p>{E(v["venue"])} · {E(v.get("booth","Booth details to follow"))}</p><p>{dt.strftime("%B %d, %Y · %I:%M %p")} {E(v["timezoneLabel"])}</p></div>{link("event-"+v["slug"]+".html","Event details","button outline")}</article>'
empty=f'<div class="empty"><p class="eyebrow">Next appearance</p><h2>The next stop is<br>still to come.</h2><p>No upcoming appearances are posted yet. Follow us on Instagram for collection updates, or get in touch about where to see us next.</p>{link(S["instagram"],"Follow on Instagram","button outline")}</div>'
body=f'<div class="wrap">{intro("Meet us in person","The collection, out in the world.","Upcoming vendor events and opportunities to see the pieces up close.")}{"".join(event_card(v) for v in upcoming) or empty}{("<section class=section><h2>Past appearances</h2>"+"".join(event_card(v) for v in past)+"</section>") if past else ""}</div>'
page('events.html','Upcoming Gem & Mineral Events','Find upcoming Black Michael Collection vendor events and opportunities to explore gems, mineral specimens and jewelry in person.',body,'events')
for v in EVENTS:
 dt=datetime.fromisoformat(v['start']);end=datetime.fromisoformat(v['end'])
 body=f'<div class="wrap"><article class="article"><p class="eyebrow">Vendor event</p><h1>{E(v["name"])}</h1><p class="lead">{E(v["description"])}</p><h2>Visit us</h2><p>{E(v["venue"])}<br>{E(v["address"])}<br>{E(v["city"])}</p><p>{dt.strftime("%B %d, %Y %I:%M %p")} – {end.strftime("%B %d, %Y %I:%M %p")} {E(v["timezoneLabel"])}</p><p>{E(v.get("booth",""))}</p><p>{E(v.get("admission","Check the organizer’s information for admission details."))}</p>{link(v["url"],"Organizer information") if v.get("url") else ""}<p><a href="events.html">← All events</a></p></article></div>'
 schema={'@type':'Event','name':v['name'],'description':v['description'],'startDate':v['start'],'endDate':v['end'],'eventAttendanceMode':'https://schema.org/OfflineEventAttendanceMode','location':{'@type':'Place','name':v['venue'],'address':v['address']+', '+v['city']}}
 page('event-'+v['slug']+'.html',v['name'],v['description'],body,'events',schema)
# Journal
page('journal.html','The Journal — Gem & Mineral Collecting','Practical notes on choosing gemstones, building a mineral collection and visiting gem shows.',f'<div class="wrap">{intro("The journal","A little closer.<br>A little more curious.","Notes on gems, collecting and the stories we discover along the way.")}<div class="grid section" style="padding-top:20px">{"".join(jcard(p) for p in POSTS)}</div></div>','journal')
for p in POSTS:
 sections=''.join(f'<section><h2>{E(s["heading"])}</h2><p>{E(s["text"])}</p></section>' for s in p['sections'])
 sources='<div class="sources"><p>Further reading</p>'+''.join(f'<a href="{E(s["url"])}" rel="noopener" target="_blank">{E(s["label"])} ↗</a>' for s in p.get('sources',[]))+'</div>' if p.get('sources') else ''
 body=f'<div class="wrap"><article class="article"><p class="eyebrow">{E(p["category"])}</p><h1>{E(p["title"])}</h1><p class="status">Black Michael Collection · <time datetime="{p["date"]}">{datetime.strptime(p["date"],"%Y-%m-%d").strftime("%B %d, %Y")}</time></p><p class="lead">{E(p["description"])}</p>{sections}{sources}<div class="note">Have a question about a piece in the collection? <a href="contact.html">Get in touch.</a></div>{link("journal.html","Back to the journal","textlink")}</article></div>'
 page('journal-'+p['slug']+'.html',p['title'],p['description'],body,'journal',{'@type':'BlogPosting','headline':p['title'],'description':p['description'],'datePublished':p['date'],'author':{'@type':'Organization','name':S['name']},'publisher':{'@type':'Organization','name':S['name']}})
# Shipping information (available only when the form endpoint is configured)
shipping_body=(R/'scripts'/'shipping-form.html').read_text()
page('shipping.html','Shipping details','Record delivery information before continuing to payment.',shipping_body,noindex=True,extra_head='<link rel="stylesheet" href="assets/shipping.css?v=1"><script src="assets/shipping.js?v=1" defer></script>')
# Contact
email=S.get('email','')
phone=S.get('phone','')
phone_link=re.sub(r'[^+0-9]', '', phone)
direct=(f'<p><strong>Phone</strong><br><a href="tel:{E(phone_link)}" style="text-decoration:underline;overflow-wrap:anywhere">{E(phone)}</a></p>' if phone else '')+(f'<p><strong>Email</strong><br><a href="mailto:{E(email)}" style="text-decoration:underline;overflow-wrap:anywhere">{E(email)}</a></p>' if email else '')
body=f'<div class="wrap">{intro("Get in touch","Contact Us","For questions about a piece, additional photographs, purchases or wholesale inquiries, please get in touch.")}<div class="contact-grid"><aside class="contact-aside"><p class="eyebrow">A direct conversation</p><h2>Contact Black Michael Collection.</h2>{direct}<hr style="border:0;border-top:1px solid #d0d0d0;margin:30px 0"><p>See collection updates and send a direct message on Instagram.</p>{link(S["instagram"],"Open Instagram","button outline")}<hr style="border:0;border-top:1px solid #d0d0d0;margin:30px 0"><p>{E(S["location"])}</p><p>Prefer to meet in person?</p>{link("events.html","View upcoming events","textlink")}</aside><form id="inquiry" data-email="{E(email)}"><div class="field"><label for="name">Your name</label><input id="name" name="name" autocomplete="name" required maxlength="100"></div><div class="field"><label for="email">Email address</label><input id="email" name="email" type="email" autocomplete="email" required maxlength="200"></div><div class="field"><label for="message">What caught your eye?</label><textarea id="message" name="message" required maxlength="4000" placeholder="Tell us about the piece or what you are looking for…"></textarea></div><p class="status">{"This opens a draft in your email app. Review and send it there." if email else "Prepare a message to paste into an Instagram DM. This form does not send or store your details."}</p><button class="button" type="submit">{"Prepare email" if email else "Copy inquiry message"} ↗</button><div id="form-status" class="form-status" role="status" aria-live="polite"></div><noscript><p>Please use the direct contact links; the message composer needs JavaScript.</p></noscript></form></div></div>'
page('contact.html','Contact Black Michael Collection','Ask about gems, mineral specimens, jewelry or upcoming events.',body,active='contact')
faqs=[('What do you offer?','Mineral specimens, cut gems, finished fine jewelry and wholesale parcels.'),('Where are you based?',S['location']+'. You can also find upcoming vendor appearances on our Events page.'),('How do you source pieces?','We source directly and through reputable sources. Ask us what sourcing information is available for the specific piece you are considering.'),('Are the pictured pieces available?','Availability is specific to each piece. Collection previews are examples, not confirmed live inventory. Contact us to confirm a piece’s current status.'),('Can I request more photographs or documentation?','Yes. Contact us with the name of the piece and tell us which views or information would help you decide.'),('Can I buy online?',('Where an item has a Buy securely link, enter your shipping information first, then continue to Clover to complete payment. Otherwise, contact us to confirm availability, price and purchase arrangements.' if SHIPPING_ENABLED else 'Where an item has a Buy securely link, it takes you to our payment provider. Otherwise, contact us to confirm availability, price and purchase arrangements.')),('What should I confirm before buying?','Confirm the description, dimensions, known treatments, condition, documentation, total price, delivery arrangements and return terms for your specific purchase.')]
page('faq.html','Frequently Asked Questions','Answers about Black Michael Collection, product inquiries, sourcing and purchasing.',f'<div class="wrap">{intro("Good to know","A few helpful answers.","Have a more specific question? We are happy to talk about an individual piece.")}<div class="faq section" style="padding-top:0">'+''.join(f'<details><summary>{E(q)}</summary><p>{E(a)}</p></details>' for q,a in faqs)+'</div></div>')
policies=S.get('policies',{})
body='<div class="wrap"><article class="article"><p class="eyebrow">Purchase information</p><h1>Shipping & policies.</h1>'
for key,title,default in [('shipping','Shipping','Contact us before purchasing to confirm shipping availability, delivery timing, cost and any insurance or signature arrangements for your destination.'),('returns','Returns & purchase terms','Return, cancellation and refund terms have not yet been published here. Request the applicable written terms for your piece before paying.'),('privacy','Privacy','This static website does not use analytics, advertising trackers or customer accounts by default. The inquiry composer does not submit or store your information on this website. Copying a message uses your device clipboard. If you send it through Instagram or your email app, that service processes it under its own terms. Hosting providers may process technical request logs. External payment providers process checkout information on their own sites.')]:
 body+=f'<h2>{title}</h2><p>{E(policies.get(key) or default)}</p>'
 if key=='privacy' and SHIPPING_ENDPOINT: body+='<p>When purchasing, your name, email, delivery address, optional phone number and selected piece are submitted securely to Formspree. Formspree records the shipping submission and sends a notification to Black Michael Collection for fulfillment. The website does not collect your card details; Clover handles payment separately. Contact us with questions about your shipping information.</p>'
body+='<p><a href="contact.html">Contact us with a question →</a></p></article></div>'
page('policies.html','Shipping, Returns & Privacy','Purchase and privacy information for Black Michael Collection.',body)
page('404.html','Page Not Found','This page could not be found.',f'<div class="wrap section"><p class="eyebrow">404</p><h1>A different kind<br>of hidden gem.</h1><p>We couldn’t find that page. Let’s get you back to the collection.</p>{link("shop.html","Explore the collection")}</div>',noindex=True)
# Logo concepts
body='<div class="wrap">'+intro('Brand directions','Two ways to make your mark.','Editable vector logo concepts are included in the source package. The Facet is used throughout this design.')+'<div class="logo-board section" style="padding-top:10px">'
for file,title,desc in [('logo-facet.svg','01 / The Facet','An emerald-cut symbol with a refined wordmark. The strongest fit for a brand spanning mineral specimens, gems and jewelry.'),('logo-monogram.svg','02 / The Collector','A circular BM monogram for a more traditional luxury identity. A useful direction for jewelry boxes, seals and social avatars.')]:
 body+=f'<article><p class="eyebrow">{title}</p><img src="assets/{file}" alt="{title} logo concept"><p>{desc}</p><a class="button light" href="assets/{file}" download>Download SVG</a></article>'
body+='</div></div>';page('brand-concepts.html','Logo Concepts','Two logo directions for Black Michael Collection.',body,noindex=True)
# Local owner helper is intentionally not linked from customer navigation.
editor=(R/'assets/editor.html').read_text();page('owner-editor.html','Content Editor','Prepare JSON updates for your GitHub repository.',editor,noindex=True)
# Metadata. No fabricated production domain or live offers.
if BASE:
 urls=''.join(f'<url><loc>{E(BASE+"/"+file)}</loc></url>' for file,noindex in PAGES if not noindex and not PREVIEW)
 (D/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+urls+'</urlset>')
(D/'robots.txt').write_text('User-agent: *\nDisallow: /\n' if PREVIEW else 'User-agent: *\nAllow: /\nDisallow: /owner-editor.html\nDisallow: /content/\n'+('Sitemap: '+BASE+'/sitemap.xml\n' if BASE else ''))
print(f'Built {len(PAGES)} HTML pages in {D}. Preview mode: {PREVIEW}')
