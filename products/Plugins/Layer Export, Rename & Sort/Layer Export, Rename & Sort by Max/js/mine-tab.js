// Mine Tab Helpers
function getMinePartEnabled(id) {
  const checkbox = getElement(id);
  return !!(checkbox && checkbox.checked);
}

// Photoshop bounds come back as plain numbers or as { _value } / { value } unit objects
function getBoundsNumber(value) {
  if (value && typeof value === "object" && typeof value._value === "number") {
    return value._value;
  }
  if (value && typeof value === "object" && typeof value.value === "number") {
    return value.value;
  }
  return Number(value) || 0;
}

function buildMinePartOneBaseCommands() {
  return [
    {
      _obj: "show",
      null: [
        {
          _enum: "ordinal",
          _ref: "layer",
          _value: "targetEnum"
        }
      ]
    },
    {
      _obj: "transform",
      _target: [
        {
          _enum: "ordinal",
          _ref: "layer",
          _value: "targetEnum"
        }
      ],
      freeTransformCenterState: {
        _enum: "quadCenterState",
        _value: "QCSAverage"
      },
      interfaceIconFrameDimmed: {
        _enum: "interpolationType",
        _value: "bicubic"
      },
      offset: {
        _obj: "offset",
        horizontal: {
          _unit: "pixelsUnit",
          _value: 0
        },
        vertical: {
          _unit: "pixelsUnit",
          _value: 0
        }
      },
      placedLayerResetTransforms: true
    },
    {
      _obj: "newPlacedLayer"
    }
  ];
}

function buildMineEditContentsCommand(documentId, layerId) {
  return {
    _obj: "placedLayerEditContents",
    documentID: documentId,
    layerID: [layerId]
  };
}

function buildMinePartTwoCommands() {
  return [
    {
      _obj: "autoCutout",
      sampleAllLayers: false
    },
    {
      _obj: "rasterizeLayer",
      _target: [
        {
          _enum: "ordinal",
          _ref: "layer",
          _value: "targetEnum"
        }
      ]
    },
    {
      _obj: "make",
      at: {
        _enum: "channel",
        _ref: "channel",
        _value: "mask"
      },
      new: {
        _class: "channel"
      },
      using: {
        _enum: "userMaskEnabled",
        _value: "revealSelection"
      }
    }
  ];
}

function buildMinePartThreeCommands() {
  return [
    {
      _obj: "copyToLayer"
    },
    {
      _obj: "delete",
      _target: [
        {
          _enum: "channel",
          _ref: "channel",
          _value: "mask"
        }
      ]
    },
    {
      _obj: "invert"
    },
    {
      _obj: "move",
      _target: [
        {
          _enum: "ordinal",
          _ref: "layer",
          _value: "targetEnum"
        }
      ],
      to: {
        _enum: "ordinal",
        _ref: "layer",
        _value: "previous"
      }
    }
  ];
}

function buildMineDeleteLayerCommand(layerId) {
  return {
    _obj: "delete",
    _target: [
      {
        _ref: "layer",
        _id: layerId
      }
    ],
    layerID: [layerId]
  };
}

async function checkLayerHasMask(runtime, layerId) {
  try {
    const result = await runtime.action.batchPlay([
      {
        _obj: "get",
        _target: [
          {
            _ref: "property",
            _property: "hasUserMask"
          },
          {
            _ref: "layer",
            _id: layerId
          }
        ]
      }
    ], {});
    return !!(result && result[0] && result[0].hasUserMask);
  } catch (error) {
    return false;
  }
}

async function selectLayerById(runtime, layerId) {
  try {
    await runtime.action.batchPlay([
      {
        _obj: "select",
        _target: [
          {
            _ref: "layer",
            _id: layerId
          }
        ],
        makeVisible: false
      }
    ], {});
  } catch (error) {}
}

// Selection, crop, save and close go through batchPlay: document.selection only exists from Photoshop 2024 (25.0)
function buildMineSetSelectionCommand(value) {
  return {
    _obj: "set",
    _target: [{ _ref: "channel", _property: "selection" }],
    to: { _enum: "ordinal", _value: value }
  };
}

async function hasActiveSelection(runtime, documentId) {
  const result = await runtime.action.batchPlay([
    {
      _obj: "get",
      _target: [{ _ref: "property", _property: "selection" }, { _ref: "document", _id: documentId }]
    }
  ], {});
  return !!(result && result[0] && result[0].selection);
}

// Image > Crop: trims the canvas to the bounds of the current selection
function buildMineCropToSelectionCommand() {
  return { _obj: "crop", delete: true };
}

async function saveDocumentInPlace(runtime, doc) {
  if (typeof doc.save === "function") {
    await doc.save();
    return;
  }

  await runtime.action.batchPlay([
    { _obj: "save", documentID: doc.id, _options: { dialogOptions: "dontDisplay" } }
  ], {});
}

// document.close() without options asks whether to save, so always close explicitly unsaved
async function closeDocumentWithoutSaving(runtime, doc) {
  if (typeof doc.closeWithoutSaving === "function") {
    await doc.closeWithoutSaving();
    return;
  }

  await runtime.action.batchPlay([
    { _obj: "close", saving: { _enum: "yesNo", _value: "no" }, documentID: doc.id }
  ], {});
}

function getTransformMode() {
  const fitRadio = getElement("mineTransformModeFit");
  const fillRadio = getElement("mineTransformModeFill");
  const bothRadio = getElement("mineTransformModeBoth");
  if (fitRadio && fitRadio.checked) return "fit";
  if (fillRadio && fillRadio.checked) return "fill";
  if (bothRadio && bothRadio.checked) return "both";
  return "fit";
}

function setTransformModeValue(nextValue) {
  getElement("mineTransformModeFit").checked = nextValue === "fit";
  getElement("mineTransformModeFill").checked = nextValue === "fill";
  getElement("mineTransformModeBoth").checked = nextValue === "both";
}

function collectMineTabPersistedSettings() {
  return {
    minePart1Enabled: getMinePartEnabled("minePart1Enabled"),
    minePart2Enabled: getMinePartEnabled("minePart2Enabled"),
    minePart3Enabled: getMinePartEnabled("minePart3Enabled"),
    minePart4Enabled: getMinePartEnabled("minePart4Enabled"),
    mineTransformMode: getTransformMode(),
    mineTransformCenterEnabled: getMinePartEnabled("mineTransformCenterEnabled"),
    mineTransformWidth: getElement("mineTransformWidth").value,
    mineTransformHeight: getElement("mineTransformHeight").value
  };
}

function applyMineTabSavedSettings(savedSettings) {
  const checkboxIds = ["minePart1Enabled", "minePart2Enabled", "minePart3Enabled", "minePart4Enabled", "mineTransformCenterEnabled"];
  for (let index = 0; index < checkboxIds.length; index += 1) {
    if (typeof savedSettings[checkboxIds[index]] === "boolean") {
      getElement(checkboxIds[index]).checked = savedSettings[checkboxIds[index]];
    }
  }

  if (savedSettings.mineTransformMode === "fit" || savedSettings.mineTransformMode === "fill" || savedSettings.mineTransformMode === "both") {
    setTransformModeValue(savedSettings.mineTransformMode);
  }

  if (typeof savedSettings.mineTransformWidth === "string") {
    getElement("mineTransformWidth").value = savedSettings.mineTransformWidth;
  }

  if (typeof savedSettings.mineTransformHeight === "string") {
    getElement("mineTransformHeight").value = savedSettings.mineTransformHeight;
  }
}

async function handleMineResetRunClick() {
  await runWithPreviewPaused(() => mine_ResetAnImageAndMaskIt(getRuntime()));
}

async function handleMineTransformRunClick() {
  await runWithPreviewPaused(() => mine_TransformLayerSize(getRuntime()));
}

function bindMineTabHandlers(saveHandler) {
  getElement("mineResetRunBtn").addEventListener("click", handleMineResetRunClick);
  getElement("mineTransformRunBtn").addEventListener("click", handleMineTransformRunClick);

  const changeIds = [
    "mineTransformModeFit",
    "mineTransformModeFill",
    "mineTransformModeBoth",
    "minePart1Enabled",
    "minePart2Enabled",
    "minePart3Enabled",
    "minePart4Enabled",
    "mineTransformCenterEnabled"
  ];
  for (let index = 0; index < changeIds.length; index += 1) {
    getElement(changeIds[index]).addEventListener("change", saveHandler);
  }

  getElement("mineTransformWidth").addEventListener("input", saveHandler);
  getElement("mineTransformHeight").addEventListener("input", saveHandler);

  const bindPartToggle = function (toggleId, stepsId, iconId) {
    const steps = getElement(stepsId);
    const icon = getElement(iconId);
    getElement(toggleId).addEventListener("click", function () {
      const willCollapse = !steps.classList.contains("is-collapsed");
      steps.classList.toggle("is-collapsed", willCollapse);
      setSharedIcon(icon, willCollapse ? "plus" : "minus");
    });
  };

  bindPartToggle("minePart1Toggle", "minePart1Steps", "minePart1Icon");
  bindPartToggle("minePart2Toggle", "minePart2Steps", "minePart2Icon");
  bindPartToggle("minePart3Toggle", "minePart3Steps", "minePart3Icon");
  bindPartToggle("minePart4Toggle", "minePart4Steps", "minePart4Icon");
}
