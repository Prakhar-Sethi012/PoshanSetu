/** Low vibration for standard button taps. */
export function vibrateTap(): void {
  navigator.vibrate?.(10);
}

/** Medium vibration for confirmations and completed actions. */
export function vibrateConfirm(): void {
  navigator.vibrate?.(40);
}

/** Dynamic vibration that scales up in pulse duration as hold progress approaches 1. */
export function vibrateHoldStep(progress: number): void {
  const clamped = Math.max(0, Math.min(1, progress));
  const durationMs = Math.round(8 + clamped * 18);
  navigator.vibrate?.(durationMs);
}

/** Global delegated listener for low tap / medium submit-confirmation haptics on buttons. */
export function installGlobalButtonHaptics(): void {
  if (typeof document === "undefined") return;
  document.addEventListener(
    "click",
    (event) => {
      const target = event.target;
      if (!(target instanceof Element)) return;
      const btn = target.closest("button, [role='button']");
      if (!btn) return;
      if (btn.hasAttribute("disabled") || btn.getAttribute("aria-disabled") === "true") return;
      const mode = btn.getAttribute("data-haptic");
      if (mode === "hold") return;
      if (mode === "confirm" || btn.getAttribute("type") === "submit") {
        vibrateConfirm();
      } else {
        vibrateTap();
      }
    },
    { capture: true, passive: true },
  );
}
