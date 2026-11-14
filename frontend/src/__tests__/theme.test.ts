/// <reference types="node" />
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import logoSvg from "../assets/logo.svg?raw";
import faviconSvg from "../../public/favicon.svg?raw";

// KAN-37: primary colour scheme switched from blue to red.

// Vitest stubs CSS imports (even `?raw`) to an empty string, so read from disk.
// (Vitest runs from frontend/, the project root.)
const css = readFileSync(resolve(process.cwd(), "src/index.css"), "utf8");

function token(name: string): string {
  const match = css.match(new RegExp(`--${name}:\\s*([^;]+);`));
  if (!match) throw new Error(`token --${name} not found in index.css`);
  return match[1].trim().toLowerCase();
}

function luminance(hex: string): number {
  const channels = hex
    .replace("#", "")
    .match(/../g)!
    .map((c) => parseInt(c, 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2];
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
}

const OLD_BLUES = ["#2563eb", "#1d4ed8", "#eff6ff"];

describe("KAN-37 red primary theme", () => {
  it("defines the red primary palette", () => {
    expect(token("color-primary")).toBe("#dc2626");
    expect(token("color-primary-hover")).toBe("#b91c1c");
    expect(token("color-primary-light")).toBe("#fef2f2");
  });

  it.each([
    ["index.css", css],
    ["logo.svg", logoSvg],
    ["favicon.svg", faviconSvg],
  ])("leaves no old blue primary in %s", (_name, source) => {
    for (const blue of OLD_BLUES) {
      expect(source.toLowerCase()).not.toContain(blue);
    }
  });

  it("recolours the logo and favicon to the red primary", () => {
    expect(logoSvg.toLowerCase()).toContain("#dc2626");
    expect(faviconSvg.toLowerCase()).toContain("#dc2626");
  });

  it("keeps non-primary tokens unchanged", () => {
    expect(token("color-text")).toBe("#1e293b");
    expect(token("color-bg")).toBe("#f1f5f9");
    expect(token("color-surface")).toBe("#ffffff");
    expect(token("color-border")).toBe("#cbd5e1");
    expect(token("radius-sm")).toBe("0.375rem");
    expect(token("radius-lg")).toBe("1rem");
  });

  it("uses the hover shade for active tab text (contrast on the light tint)", () => {
    const rule = css.match(/\.tab-active\s*\{([^}]*)\}/)![1];
    expect(rule).toContain("color: var(--color-primary-hover)");
  });

  it("uses the hover shade for links inside the grey login box", () => {
    const rule = css.match(/\.login-box a\s*\{([^}]*)\}/)![1];
    expect(rule).toContain("color: var(--color-primary-hover)");
  });

  it.each([
    ["button text on primary", "#ffffff", "color-primary"],
    ["button text on hover", "#ffffff", "color-primary-hover"],
    ["links and h2 on surface", "color-surface", "color-primary"],
    ["active tab text on light tint", "color-primary-light", "color-primary-hover"],
    ["login-box link on page background", "color-bg", "color-primary-hover"],
  ])("meets WCAG AA for %s", (_label, a, b) => {
    const resolve = (v: string) => (v.startsWith("#") ? v : token(v));
    expect(contrast(resolve(a), resolve(b))).toBeGreaterThanOrEqual(4.5);
  });
});
