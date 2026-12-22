from .base import *
from .monitor import run
for module in sys.argv[1:]:
    print(module,flush=True)
    check(run(module)==0,module)
