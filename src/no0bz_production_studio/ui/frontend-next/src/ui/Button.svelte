<script>
  // variant: primary | secondary | ghost | danger | approve   size: sm | md | icon
  let { variant = "secondary", size = "md", href, type = "button", class: extra = "", children, ...rest } = $props();
  const base =
    "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-xl border font-medium no-underline select-none " +
    "transition-[background-color,border-color,color,box-shadow,transform] duration-150 ease-out-soft active:scale-[0.98] " +
    "disabled:pointer-events-none disabled:opacity-50";
  const sizes = { sm: "h-8 px-3 text-[13px]", md: "h-10 px-4", icon: "size-10 p-0" };
  const variants = {
    primary: "border-accent bg-accent text-on-accent shadow-[0_1px_0_rgb(255_255_255/0.25)_inset] hover:border-accent-hover hover:bg-accent-hover font-semibold",
    secondary: "border-line bg-raised text-fg hover:border-line-strong hover:bg-hover",
    ghost: "border-transparent bg-transparent text-muted hover:bg-hover hover:text-fg",
    danger: "border-bad-fill bg-bad-fill text-white hover:brightness-110",
    approve: "border-ok-fill bg-ok-fill text-white hover:brightness-110",
  };
  const cls = $derived(`${base} ${sizes[size]} ${variants[variant]} ${extra}`);
</script>

{#if href}
  <a {href} class={cls} {...rest}>{@render children?.()}</a>
{:else}
  <button {type} class={cls} {...rest}>{@render children?.()}</button>
{/if}
