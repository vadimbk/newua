import sys; sys.path.insert(0,'.')
from fb_lib import *
for u in ['https://www.jakemy.com/sitemap_index.xml','https://www.jakemy.com/product-sitemap.xml','https://www.jakemy.com/wp-sitemap.xml','https://www.jakemy.com/wp-sitemap-posts-product-1.xml','https://www.jakemy.com/?s=op13&post_type=product']:
    print(u,fetch(u))
