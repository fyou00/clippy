import type { Transition } from "motion/react";

export const windowSpring: Transition = {
  type: "spring",
  stiffness: 460,
  damping: 34,
  mass: 0.8,
};

export const highlightSpring: Transition = {
  type: "spring",
  stiffness: 520,
  damping: 38,
  mass: 0.7,
};

export const pillSpring: Transition = {
  type: "spring",
  stiffness: 500,
  damping: 36,
};

export const popSpring: Transition = {
  type: "spring",
  stiffness: 580,
  damping: 30,
};
