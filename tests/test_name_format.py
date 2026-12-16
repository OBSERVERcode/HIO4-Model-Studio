from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"HIO4 Studio/kernel"))
from hio4_symbols import localized_name
from hio4_model_import import import_settings
model=dict(author="UTT",name_en="A-7 Corsair II",name_zh="A-7 海盗 II")
def label(**kw):
    return localized_name(model,"USA",year=1970,options=import_settings(kw))
assert label()=="[1970] A-7 海盗 II"
assert label(name_language="en")=="[1970] A-7 Corsair II"
assert label(name_format="[country]-[year]")=="[USA]-[1970] A-7 海盗 II"
assert label(name_format="{name} · {country} [author]",name_language="auto")=="A-7 海盗 II · USA [UTT]"
assert label(name_format="")=="A-7 海盗 II"
for invalid in ("[contry]","{year]","[]","[YEAR]"):
    try:label(name_format=invalid)
    except ValueError:continue
    raise AssertionError(invalid)
print("Name formats OK")
