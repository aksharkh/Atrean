interface TypeTextProps {
  text: string
  /** ms before the first character appears. */
  delay?: number
  /** ms between characters. */
  speed?: number
}

/**
 * Text that types itself in, one character at a time. Every character is in the layout from the
 * start (just invisible), so nothing jumps as it appears. Words never break in the middle.
 * Screen readers get the whole sentence at once.
 */
export function TypeText({ text, delay = 0, speed = 24 }: TypeTextProps) {
  const words = text.split(' ')
  // Position of each word's first character in the whole text (+1 for each space).
  const starts = words.map((_, i) => words.slice(0, i).reduce((sum, word) => sum + word.length + 1, 0))

  return (
    <span aria-label={text}>
      {words.map((word, wordIndex) => (
        <span key={wordIndex} aria-hidden>
          <span className="inline-block whitespace-nowrap">
            {[...word].map((char, charIndex) => (
              <span
                key={charIndex}
                className="inline-block animate-char"
                style={{
                  animationDelay: `${delay + (starts[wordIndex] + charIndex) * speed}ms`,
                }}
              >
                {char}
              </span>
            ))}
          </span>
          {wordIndex < words.length - 1 && ' '}
        </span>
      ))}
    </span>
  )
}
