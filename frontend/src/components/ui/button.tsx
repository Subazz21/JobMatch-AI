import * as React from "react";
import { cn } from "@/lib/utils";

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost";
  size?: "sm" | "md" | "lg";
}

export function buttonClasses({
  variant = "primary",
  size = "md",
  className,
}: {
  variant?: ButtonProps["variant"];
  size?: ButtonProps["size"];
  className?: string;
} = {}): string {
  return cn(
    "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md font-medium transition-colors disabled:pointer-events-none disabled:opacity-50",
    {
      "bg-brand-blue text-white hover:bg-blue-600 shadow-sm":
        variant === "primary",
      "bg-muted text-foreground hover:bg-muted/80 border border-border":
        variant === "secondary",
      "border border-border bg-transparent text-foreground hover:bg-muted":
        variant === "outline",
      "text-muted-foreground hover:bg-muted hover:text-foreground":
        variant === "ghost",
    },
    {
      "h-9 px-3.5 text-sm": size === "sm",
      "h-10 px-4 text-sm": size === "md",
      "h-11 px-6 text-sm sm:text-base": size === "lg",
    },
    className
  );
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", type = "button", ...props }, ref) => {
    return (
      <button
        ref={ref}
        type={type}
        className={buttonClasses({ variant, size, className })}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";
