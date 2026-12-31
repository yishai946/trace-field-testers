"""Patches the sign-out navigation in the checked-out app, to find out why it ends on a blank screen."""
import sys

path, variant = sys.argv[1], sys.argv[2]
source = open(path, encoding="utf-8").read()
old = """    if (router.canDismiss()) router.dismissAll();
    router.replace(routes.login);
"""
log = "const dump = (t: string) => console.log('NAVSTATE', t, JSON.stringify(nav.getRootState(), (k, v) => (['key', 'history', 'preloadedRoutes', 'routeNames', 'type', 'stale'].includes(k) ? undefined : v)));\n"
new = {
    "log": "    " + log + "    dump('before');\n    if (router.canDismiss()) router.dismissAll();\n    dump('dismissed');\n"
    "    router.replace(routes.login);\n    dump('replaced');\n    setTimeout(() => dump('later'), 3000);\n",
    "tick": "    if (router.canDismiss()) router.dismissAll();\n    await new Promise((r) => setTimeout(r, 600));\n    router.replace(routes.login);\n",
    "replace": "    router.replace(routes.login);\n",
}[variant]
assert old in source
source = source.replace(old, new)
if variant == "log":
    source = "import { useNavigationContainerRef } from 'expo-router';\n" + source
    mark = "  const [leaving, setLeaving] = useState(false);\n"
    assert mark in source
    source = source.replace(mark, "  const nav = useNavigationContainerRef();\n" + mark)
open(path, "w", encoding="utf-8").write(source)
