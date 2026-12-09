# UV Max Power - undoable command that writes UVs of a mesh WITHOUT construction history.
# Loaded on demand by UVMaxPower_WriteUV.apply_uvs (cmds.loadPlugin). Python 2 and 3.
# The data is handed over through UVMaxPower_WriteUV._PENDING[token]; the command only gets the token.
import maya.api.OpenMaya as om


def maya_useNewAPI():
    """Tell Maya this plugin uses the Python API 2.0."""
    pass


class UVMaxPowerSetUVs(om.MPxCommand):
    NAME = "uvMaxPowerSetUVs"

    def __init__(self):
        om.MPxCommand.__init__(self)
        self.dag = None
        self.uv_set = ""
        self.old = None
        self.new = None

    @staticmethod
    def creator():
        return UVMaxPowerSetUVs()

    def isUndoable(self):
        return True

    def doIt(self, args):
        import sys
        token = args.asString(0)
        # UVMaxPower_WriteUV (or UVMaxPower_Core) holds the data
        pending = getattr(sys.modules.get("UVMaxPower.UVMaxPower_WriteUV"), "_PENDING", None)
        if pending is None or token not in pending:
            from UVMaxPower import UVMaxPower_Core
            pending = UVMaxPower_Core._PENDING
        mesh, table = pending.pop(token)
        sel = om.MSelectionList()
        sel.add(mesh)
        self.dag = sel.getDagPath(0)
        self.dag.extendToShape()
        fn = om.MFnMesh(self.dag)
        self.uv_set = fn.currentUVSetName()
        us, vs = fn.getUVs(self.uv_set)
        self.old = (om.MFloatArray(us), om.MFloatArray(vs))
        for uv, (u, v) in table.items():
            us[uv] = u
            vs[uv] = v
        self.new = (us, vs)
        self.redoIt()

    def redoIt(self):
        om.MFnMesh(self.dag).setUVs(self.new[0], self.new[1], self.uv_set)

    def undoIt(self):
        om.MFnMesh(self.dag).setUVs(self.old[0], self.old[1], self.uv_set)


def initializePlugin(plugin):
    om.MFnPlugin(plugin, "MAX Collections", "1.0").registerCommand(
        UVMaxPowerSetUVs.NAME, UVMaxPowerSetUVs.creator)


def uninitializePlugin(plugin):
    om.MFnPlugin(plugin).deregisterCommand(UVMaxPowerSetUVs.NAME)
