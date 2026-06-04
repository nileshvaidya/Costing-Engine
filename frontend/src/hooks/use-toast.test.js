import { reducer } from "./use-toast";

// We test the reducer directly since it contains the core logic and doesn't
// require a React rendering context.

const emptyState = { toasts: [] };

describe("use-toast reducer", () => {
  describe("ADD_TOAST", () => {
    it("adds a toast to empty state", () => {
      const action = {
        type: "ADD_TOAST",
        toast: { id: "1", title: "Hello", open: true },
      };
      const result = reducer(emptyState, action);
      expect(result.toasts).toHaveLength(1);
      expect(result.toasts[0].id).toBe("1");
    });

    it("limits toasts to TOAST_LIMIT (1)", () => {
      const state = {
        toasts: [{ id: "existing", title: "Old", open: true }],
      };
      const action = {
        type: "ADD_TOAST",
        toast: { id: "new", title: "New", open: true },
      };
      const result = reducer(state, action);
      // TOAST_LIMIT is 1, so only the newest toast remains
      expect(result.toasts).toHaveLength(1);
      expect(result.toasts[0].id).toBe("new");
    });
  });

  describe("UPDATE_TOAST", () => {
    it("updates an existing toast by id", () => {
      const state = {
        toasts: [{ id: "1", title: "Original", open: true }],
      };
      const action = {
        type: "UPDATE_TOAST",
        toast: { id: "1", title: "Updated" },
      };
      const result = reducer(state, action);
      expect(result.toasts[0].title).toBe("Updated");
      expect(result.toasts[0].open).toBe(true); // unchanged field preserved
    });

    it("does not modify other toasts", () => {
      const state = {
        toasts: [
          { id: "1", title: "A" },
          { id: "2", title: "B" },
        ],
      };
      // Note: with TOAST_LIMIT=1 this wouldn't normally happen, but we test
      // the reducer logic in isolation
      const action = {
        type: "UPDATE_TOAST",
        toast: { id: "1", title: "A2" },
      };
      const result = reducer(state, action);
      expect(result.toasts[1].title).toBe("B");
    });
  });

  describe("DISMISS_TOAST", () => {
    it("sets open to false for a specific toast", () => {
      const state = {
        toasts: [{ id: "1", title: "T", open: true }],
      };
      const action = { type: "DISMISS_TOAST", toastId: "1" };
      const result = reducer(state, action);
      expect(result.toasts[0].open).toBe(false);
    });

    it("dismisses all toasts when toastId is undefined", () => {
      const state = {
        toasts: [
          { id: "1", open: true },
          { id: "2", open: true },
        ],
      };
      const action = { type: "DISMISS_TOAST", toastId: undefined };
      const result = reducer(state, action);
      result.toasts.forEach((t) => expect(t.open).toBe(false));
    });
  });

  describe("REMOVE_TOAST", () => {
    it("removes a specific toast by id", () => {
      const state = {
        toasts: [
          { id: "1", title: "A" },
          { id: "2", title: "B" },
        ],
      };
      const action = { type: "REMOVE_TOAST", toastId: "1" };
      const result = reducer(state, action);
      expect(result.toasts).toHaveLength(1);
      expect(result.toasts[0].id).toBe("2");
    });

    it("removes all toasts when toastId is undefined", () => {
      const state = {
        toasts: [{ id: "1" }, { id: "2" }],
      };
      const action = { type: "REMOVE_TOAST", toastId: undefined };
      const result = reducer(state, action);
      expect(result.toasts).toHaveLength(0);
    });
  });

  describe("unknown action", () => {
    it("returns state unchanged for unknown action types", () => {
      const state = { toasts: [{ id: "1" }] };
      const result = reducer(state, { type: "UNKNOWN" });
      expect(result).toEqual(state);
    });
  });
});
