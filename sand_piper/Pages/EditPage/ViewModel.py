from adafruit_macropad import MacroPad
from sand_piper.EventBus import EncoderEvent, EventBus, KeyEvent
from sand_piper.Models.Model import ControlPage
from sand_piper.Pages.EditSettings.Display import EditSettingsDisplay


def _truncate(text: str, maxLen: int = 21) -> str:
    if len(text) > maxLen:
        return text[:maxLen - 2] + ".."
    return text


class EditPageViewModel:
    _dimOrange = 0x160800
    _focusOrange = 0xAA3300
    _activeOrange = 0xEE4400
    _dimRed = 0x330000
    _activeRed = 0xDD0000
    _dimGreen = 0x003300
    _activeGreen = 0x00DD00

    def __init__(
        self,
        view: EditSettingsDisplay,
        page: ControlPage,
        canDelete: bool,
        onComplete,
        pageIndex: int = 0,
        pageCount: int = None,
        onMovePage=None,
    ):
        self._view = view
        self._page = page
        self._canDelete = canDelete
        self._onComplete = onComplete
        self._pageCount = pageCount if pageCount is not None else (2 if canDelete else 1)
        self._pageIndex = pageIndex % max(1, self._pageCount)
        self._initialPageIndex = self._pageIndex
        self._onMovePage = onMovePage
        self._movingOrder = False
        self._optionIndex = 0
        self._pixels = None

    @property
    def _canModifyList(self) -> bool:
        return self._canDelete and self._pageCount > 1

    def __enterMoveMode(self):
        self._optionIndex = 1
        self._initialPageIndex = self._pageIndex
        self._movingOrder = True
        self.__updateView()
        self.__initPixels()

    def __commitMoveMode(self):
        self._movingOrder = False
        self.__updateView()
        self.__initPixels()

    def __cancelMoveMode(self):
        if self._pageIndex != self._initialPageIndex:
            self._pageIndex = self._initialPageIndex
            if self._onMovePage is not None:
                self._onMovePage(self._pageIndex)
        self._movingOrder = False
        self.__updateView()
        self.__initPixels()

    def __activateFocusedOption(self):
        if self._optionIndex == 0:
            self._onComplete("title")
        elif self._optionIndex == 1 and self._canModifyList:
            self.__enterMoveMode()
        elif self._optionIndex == 2 and self._canModifyList:
            self._onComplete("delete")

    def __onKeyDown(self, event: KeyEvent):
        if self._movingOrder:
            if event.key_number == 9:
                self._pixels[9] = self._activeRed
                self._pixels.show()
                self.__cancelMoveMode()
                return

            if event.key_number == 3 or event.key_number == 11:
                if event.key_number == 3:
                    self._pixels[3] = self._activeOrange
                else:
                    self._pixels[11] = self._activeGreen
                self._pixels.show()
                self.__commitMoveMode()
                return
            return

        if event.key_number == 0:
            self._optionIndex = 0
            self._pixels[0] = self._activeOrange
            self._pixels.show()
            self._onComplete("title")
            return

        if event.key_number == 3 and self._canModifyList:
            self._pixels[3] = self._activeOrange
            self._pixels.show()
            self.__enterMoveMode()
            return

        if event.key_number == 6 and self._canModifyList:
            self._optionIndex = 2
            self._pixels[6] = self._activeOrange
            self._pixels.show()
            self._onComplete("delete")
            return

        if event.key_number == 9:
            self._pixels[9] = self._activeRed
            self._pixels.show()
            self._onComplete(None)
            return

        if event.key_number == 11:
            self._pixels[11] = self._activeGreen
            self._pixels.show()
            self.__activateFocusedOption()
            return

    def __onKeyUp(self, event: KeyEvent):
        if self._pixels is None:
            return
        self.__updateView()
        self.__initPixels()

    def __onEncChange(self, event: EncoderEvent):
        if not self._canModifyList:
            return
        if self._movingOrder:
            self._pageIndex = (self._pageIndex + event.delta) % self._pageCount
            if self._onMovePage is not None:
                self._onMovePage(self._pageIndex)
            self.__updateView()
            self.__initPixels()
            return
        self._optionIndex = (self._optionIndex + event.delta) % 3
        self.__updateView()
        self.__initPixels()

    def __onEncSwitchDown(self, event: EncoderEvent):
        if self._movingOrder:
            self.__commitMoveMode()
            return
        self.__activateFocusedOption()

    def __updateView(self):
        self._view.setTitle(_truncate(f"PAGE: {self._page.name}"))
        if self._movingOrder:
            primaryLabel = "DONE"
        elif self._optionIndex == 2 and self._canModifyList:
            primaryLabel = "DEL"
        else:
            primaryLabel = "EDIT"
        self._view.setPrimaryLabel(primaryLabel)

        titlePrefix = "> title" if self._optionIndex == 0 else "  title"
        self._view.setText(0, _truncate(f"{titlePrefix}: {self._page.name}"))

        if self._canModifyList:
            orderPrefix = "> order" if self._optionIndex == 1 else "  order"
            posStr = f"{self._pageIndex + 1}/{self._pageCount}"
            orderVal = f"[{posStr}]" if self._movingOrder else posStr
            self._view.setText(1, _truncate(f"{orderPrefix}: {orderVal}"))

            delPrefix = "> delete page" if self._optionIndex == 2 else "  delete page"
            self._view.setText(2, delPrefix)
        else:
            self._view.setText(1, "  order: 1/1")
            self._view.setText(2, "  (only page)")
        self._view.show()

    def __initPixels(self):
        self._pixels.fill(0x000000)
        if self._movingOrder:
            self._pixels[3] = self._activeOrange
            self._pixels[9] = self._dimRed
            self._pixels[11] = self._dimGreen
            self._pixels.show()
            return

        self._pixels[0] = (
            self._focusOrange if self._optionIndex == 0 else self._dimOrange
        )
        if self._canModifyList:
            self._pixels[3] = (
                self._focusOrange if self._optionIndex == 1 else self._dimOrange
            )
            self._pixels[6] = (
                self._focusOrange if self._optionIndex == 2 else self._dimOrange
            )
        self._pixels[9] = self._dimRed
        self._pixels[11] = self._dimGreen
        self._pixels.show()

    def update(self):
        pass

    def connect(self, macroPad: MacroPad, eventBus: EventBus):
        macroPad.pixels.auto_write = False
        macroPad.display.root_group = self._view.group
        self._pixels = macroPad.pixels
        self.__updateView()
        self.__initPixels()
        eventBus.setOnKeyDown(self.__onKeyDown)
        eventBus.setOnKeyUp(self.__onKeyUp)
        eventBus.setOnEncChange(self.__onEncChange)
        eventBus.setOnEncSwitchDown(self.__onEncSwitchDown)

    def disconnect(self):
        if self._pixels is not None:
            self._pixels.fill(0x000000)
            self._pixels.show()
            self._pixels = None
