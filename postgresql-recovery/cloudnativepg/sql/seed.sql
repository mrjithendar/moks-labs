-- Deterministic synthetic rows: the same id always gives the same body. Called with :from and :to.
insert into payload(id, body)
select g, md5(g||':1')||md5(g||':2')||md5(g||':3')||md5(g||':4')||md5(g||':5')||md5(g||':6')||md5(g||':7')||md5(g||':8')
from generate_series(:from, :to) g;
