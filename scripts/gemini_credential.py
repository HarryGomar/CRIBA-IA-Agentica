"""Use the current Windows user's Credential Manager for the Grants API key."""

import argparse
from collections.abc import MutableMapping
import ctypes
from ctypes import wintypes
import os
import subprocess
import sys


TARGET = "Grants/Gemini API key"
CRED_TYPE_GENERIC = 1
CRED_PERSIST_LOCAL_MACHINE = 2
ERROR_NOT_FOUND = 1168


class Credential(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", wintypes.FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.c_void_p),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


def read_key() -> str | None:
    if sys.platform != "win32":
        return None
    api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    api.CredReadW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.POINTER(Credential)),
    ]
    api.CredReadW.restype = wintypes.BOOL
    api.CredFree.argtypes = [ctypes.c_void_p]
    api.CredFree.restype = None
    pointer = ctypes.POINTER(Credential)()
    if not api.CredReadW(TARGET, CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)):
        error = ctypes.get_last_error()
        if error == ERROR_NOT_FOUND:
            return None
        raise ctypes.WinError(error)
    try:
        entry = pointer.contents
        value = ctypes.string_at(entry.CredentialBlob, entry.CredentialBlobSize)
        try:
            return value.decode("utf-16-le").rstrip("\0")
        except UnicodeDecodeError:
            raise ValueError("La credencial guardada tiene un formato incorrecto. Guarda la clave de nuevo.") from None
    finally:
        api.CredFree(pointer)


def save_key(key: str) -> None:
    if sys.platform != "win32":
        raise OSError("Windows Credential Manager no está disponible en este sistema.")
    if not key or any(character.isspace() or not character.isprintable() for character in key):
        raise ValueError("La clave contiene espacios o caracteres de control.")
    key_bytes = key.encode("utf-16-le")
    if len(key_bytes) > 2560:
        raise ValueError("La clave supera el tamaño admitido por el Administrador de credenciales.")
    api = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
    api.CredWriteW.argtypes = [ctypes.POINTER(Credential), wintypes.DWORD]
    api.CredWriteW.restype = wintypes.BOOL
    buffer = ctypes.create_string_buffer(key_bytes)
    entry = Credential(
        Type=CRED_TYPE_GENERIC, TargetName=TARGET, CredentialBlobSize=len(key_bytes),
        CredentialBlob=ctypes.addressof(buffer), Persist=CRED_PERSIST_LOCAL_MACHINE, UserName="Grants",
    )
    try:
        if not api.CredWriteW(ctypes.byref(entry), 0):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        ctypes.memset(buffer, 0, ctypes.sizeof(buffer))


def apply_saved_key(environment: MutableMapping[str, str]) -> bool:
    cloud = environment.get("GOOGLE_GENAI_USE_ENTERPRISE") or environment.get("GOOGLE_GENAI_USE_VERTEXAI", "")
    if cloud.casefold() in ("true", "1") or environment.get("GOOGLE_API_KEY") or environment.get("GEMINI_API_KEY"):
        return True
    key = read_key()
    if not key:
        return False
    environment["GOOGLE_API_KEY"] = key
    return True


def prompt_and_save(*, use_environment: bool = False) -> str | None:
    if use_environment:
        key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")
        if key:
            save_key(key.strip())
            return key.strip()
    import tkinter as tk
    from tkinter import messagebox, simpledialog

    window = tk.Tk()
    window.withdraw()
    window.attributes("-topmost", True)
    try:
        key = simpledialog.askstring(
            "Save Grants Gemini key",
            "Paste the Google AI Studio key to save it for future Grants runs on this PC.",
            show="*", parent=window,
        )
        if not key or not key.strip():
            return None
        key = key.strip()
        try:
            save_key(key)
        except (OSError, ValueError) as error:
            messagebox.showerror("Save Grants Gemini key", str(error), parent=window)
            raise
        return key
    finally:
        window.destroy()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("save", "status", "run"))
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.action == "status":
            saved = bool(read_key())
            print("Clave de Gemini guardada." if saved else "No hay una clave de Gemini guardada.")
            return 0 if saved else 1
        if args.action == "save":
            return 0 if prompt_and_save(use_environment=True) else 1
        command = args.command[1:] if args.command[:1] == ["--"] else args.command
        if not command:
            parser.error("Indica un comando después de run --.")
        env = dict(os.environ)
        if not apply_saved_key(env):
            key = prompt_and_save()
            if not key:
                return 1
            env["GOOGLE_API_KEY"] = key
        return subprocess.run(command, env=env).returncode
    except (OSError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
