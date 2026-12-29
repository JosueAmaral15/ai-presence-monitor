from __future__ import annotations

import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Protocol

from .store import RemoteQuestion


class GuiDispatchError(RuntimeError):
    pass


@dataclass(frozen=True)
class WindowTarget:
    window_id: str
    title: str
    pattern: str


class GuiAnswerDispatcher(Protocol):
    def capture_target(
        self,
        *,
        title_pattern: str,
        window_id: str | None = None,
    ) -> WindowTarget: ...

    def dispatch(self, question: RemoteQuestion) -> None: ...

    def dispatch_text(
        self,
        *,
        target: WindowTarget,
        text: str,
        allow_title_change: bool = False,
    ) -> None: ...


class X11GuiAnswerDispatcher:
    def __init__(self, *, x_ratio: float, y_ratio: float):
        if not 0 <= x_ratio <= 1:
            raise GuiDispatchError("A proporcao horizontal precisa estar entre 0 e 1.")
        if not 0 <= y_ratio <= 1:
            raise GuiDispatchError("A proporcao vertical precisa estar entre 0 e 1.")
        self.x_ratio = x_ratio
        self.y_ratio = y_ratio

    def capture_target(
        self,
        *,
        title_pattern: str,
        window_id: str | None = None,
    ) -> WindowTarget:
        self._require_tool("xdotool")
        try:
            compiled = re.compile(title_pattern)
        except re.error as exc:
            raise GuiDispatchError(f"Padrao de titulo invalido: {exc}.") from exc

        result = self._run(
            ["xdotool", "search", "--onlyvisible", "--name", title_pattern],
            check=False,
        )
        visible_candidates = list(
            dict.fromkeys(
                line.strip()
                for line in result.stdout.decode("utf-8", errors="replace").splitlines()
                if line.strip().isdigit()
            )
        )
        if window_id:
            exact_window_id = self._validate_window_id(window_id)
            candidates = (
                [exact_window_id]
                if exact_window_id in visible_candidates
                else []
            )
        else:
            candidates = visible_candidates

        matches: list[WindowTarget] = []
        for candidate in candidates:
            title = self._window_title(candidate)
            if compiled.search(title):
                matches.append(
                    WindowTarget(
                        window_id=candidate,
                        title=title,
                        pattern=title_pattern,
                    )
                )

        if not matches:
            raise GuiDispatchError("Nenhuma janela visivel corresponde ao titulo configurado.")
        if len(matches) != 1:
            ids = ", ".join(target.window_id for target in matches)
            raise GuiDispatchError(
                f"Mais de uma janela corresponde ao titulo configurado: {ids}."
            )
        return matches[0]

    def dispatch(self, question: RemoteQuestion) -> None:
        if not question.answer:
            raise GuiDispatchError("A pergunta nao possui resposta para entregar.")
        if not question.target_window_id or not question.target_window_pattern:
            raise GuiDispatchError("A pergunta nao possui uma janela X11 vinculada.")

        self.dispatch_text(
            target=WindowTarget(
                window_id=question.target_window_id,
                title=question.target_window_title or "",
                pattern=question.target_window_pattern,
            ),
            text=question.answer,
        )

    def dispatch_text(
        self,
        *,
        target: WindowTarget,
        text: str,
        allow_title_change: bool = False,
    ) -> None:
        if not text:
            raise GuiDispatchError("O texto para entrega nao pode ficar vazio.")
        self.dispatch_actions(
            target=target, text=text, allow_title_change=allow_title_change,
        )

    def dispatch_actions(
        self,
        *,
        target: WindowTarget,
        text: str,
        allow_title_change: bool = False,
        click: str = "left",
        press_enter: bool = True,
        cancel: threading.Event | None = None,
        verify_foreground: bool = False,
    ) -> None:
        if click not in ("none", "left", "right", "double_left"):
            raise GuiDispatchError("Invalid click action.")

        def checkpoint() -> None:
            if cancel is not None and cancel.is_set():
                raise GuiDispatchError("Cancelled; already emitted input cannot be undone.")

        def keyboard_checkpoint() -> None:
            checkpoint()
            if verify_foreground:
                active = self._run(["xdotool", "getactivewindow"]).stdout.decode().strip()
                if active != validated_target.window_id:
                    raise GuiDispatchError("Target lost focus; keyboard input stopped.")

        checkpoint()
        self._require_tool("xdotool")
        if text:
            self._require_tool("xclip")
        validated_target = self.capture_target(
            title_pattern=target.pattern,
            window_id=target.window_id,
        )
        if (
            not allow_title_change
            and target.title
            and validated_target.title != target.title
        ):
            raise GuiDispatchError(
                "O titulo da janela alvo mudou desde a publicacao da pergunta."
            )
        geometry = self._window_geometry(validated_target.window_id)
        click_x = min(geometry["WIDTH"] - 1, round(geometry["WIDTH"] * self.x_ratio))
        click_y = min(geometry["HEIGHT"] - 1, round(geometry["HEIGHT"] * self.y_ratio))

        previous_clipboard = self._read_clipboard() if text else None
        try:
            checkpoint()
            if text:
                self._write_clipboard(text.encode("utf-8"))
            self._run(
                ["xdotool", "windowactivate", "--sync", validated_target.window_id]
            )
            checkpoint()
            self._run(
                [
                    "xdotool",
                    "mousemove",
                    "--sync",
                    "--window",
                    validated_target.window_id,
                    str(click_x),
                    str(click_y),
                ]
            )
            checkpoint()
            if click != "none":
                arguments = ["xdotool", "click", "--window", validated_target.window_id]
                if click == "double_left":
                    arguments += ["--repeat", "2", "--delay", "100"]
                self._run(arguments + ["3" if click == "right" else "1"])
            if text:
                keyboard_checkpoint()
                self._run(["xdotool", "key", "--clearmodifiers", "ctrl+v"])
            if press_enter:
                keyboard_checkpoint()
                self._run(["xdotool", "key", "--clearmodifiers", "Return"])
            time.sleep(0.1)
        finally:
            if text:
                self._write_clipboard(previous_clipboard or b"")

    def _window_title(self, window_id: str) -> str:
        result = self._run(["xdotool", "getwindowname", window_id])
        title = result.stdout.decode("utf-8", errors="replace").strip()
        if not title:
            raise GuiDispatchError(f"A janela {window_id} nao possui titulo.")
        return title

    def _window_geometry(self, window_id: str) -> dict[str, int]:
        result = self._run(["xdotool", "getwindowgeometry", "--shell", window_id])
        geometry: dict[str, int] = {}
        for raw_line in result.stdout.decode("ascii", errors="ignore").splitlines():
            if "=" not in raw_line:
                continue
            key, value = raw_line.split("=", 1)
            if key in {"WIDTH", "HEIGHT"} and value.isdigit():
                geometry[key] = int(value)
        if geometry.get("WIDTH", 0) <= 0 or geometry.get("HEIGHT", 0) <= 0:
            raise GuiDispatchError(f"Geometria invalida para a janela {window_id}.")
        return geometry

    def _read_clipboard(self) -> bytes | None:
        result = self._run(
            ["xclip", "-selection", "clipboard", "-out"],
            check=False,
        )
        return result.stdout if result.returncode == 0 else None

    def _write_clipboard(self, value: bytes) -> None:
        self._run(
            ["xclip", "-selection", "clipboard", "-in"],
            input_data=value,
            discard_output=True,
        )

    @staticmethod
    def _validate_window_id(window_id: str) -> str:
        if not window_id.isdigit():
            raise GuiDispatchError("O ID da janela X11 precisa ser numerico.")
        return window_id

    @staticmethod
    def _require_tool(name: str) -> None:
        if shutil.which(name) is None:
            raise GuiDispatchError(f"Ferramenta obrigatoria nao encontrada: {name}.")

    @staticmethod
    def _run(
        command: list[str],
        *,
        input_data: bytes | None = None,
        check: bool = True,
        discard_output: bool = False,
    ) -> subprocess.CompletedProcess[bytes]:
        try:
            if discard_output:
                result = subprocess.run(
                    command,
                    input=input_data,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                    timeout=5,
                )
            else:
                result = subprocess.run(
                    command,
                    input=input_data,
                    capture_output=True,
                    check=False,
                    timeout=5,
                )
        except subprocess.TimeoutExpired as exc:
            raise GuiDispatchError("GUI command timed out; input may be partial.") from exc
        except OSError as exc:
            raise GuiDispatchError(f"Falha ao executar {command[0]}: {exc}.") from exc
        if check and result.returncode != 0:
            detail = (
                result.stderr.decode("utf-8", errors="replace").strip()
                if result.stderr
                else ""
            )
            suffix = f": {detail}" if detail else ""
            raise GuiDispatchError(
                f"Comando {command[0]} falhou com codigo {result.returncode}{suffix}."
            )
        return result
