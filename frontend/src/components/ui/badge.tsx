import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "accent" | "outline" | "demo";
}

export function Badge({
  className,
  variant = "default",
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium tracking-tight",
        {
          "bg-muted text-muted-foreground border border-border":
            variant === "default",
          "bg-brand-blue/10 text-brand-blue dark:text-blue-400 border border-brand-blue/25":
            variant === "accent",
          "border border-border text-foreground": variant === "outline",
          "bg-amber-500/10 text-amber-700 dark:text-amber-300 border border-amber-500/30":
            variant === "demo",
        },
        className
      )}
      {...props}
    />
  );
}
