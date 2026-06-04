import { cn } from "./utils";

describe("cn utility", () => {
  it("merges simple class names", () => {
    expect(cn("foo", "bar")).toBe("foo bar");
  });

  it("handles conditional classes via clsx syntax", () => {
    expect(cn("base", false && "hidden", "visible")).toBe("base visible");
  });

  it("resolves tailwind conflicts (last wins)", () => {
    const result = cn("px-2 py-1", "px-4");
    expect(result).toContain("px-4");
    expect(result).not.toContain("px-2");
  });

  it("handles empty/undefined inputs gracefully", () => {
    expect(cn()).toBe("");
    expect(cn(undefined, null, "a")).toBe("a");
  });

  it("handles array inputs", () => {
    expect(cn(["a", "b"])).toBe("a b");
  });
});
