\version "2.24.3"

global = {
  \time 4/4
  \partial 4
  \key d \minor
}

Key =  \key d \minor

soprano = \relative c'' {
  \repeat volta 2 {
    a4 |
    d c bes a |
    g2 a4\fermata e' |
    f f  e8[ d] e4 |
    d2.\fermata 
  }
  \break
  f4 |
  e8[ d] c4 d e |
  \barNumberCheck #10
  f2 f4\fermata  c |
  d c  bes8[ a] bes4 |
  a2.\fermata f'4 |
  \break
   e8[ f] g4 f e |
  d2 e4\fermata  a, |
  \barNumberCheck #15
  bes a g c |
  a2.\fermata  \bar "|."
}

alto = \relative c' {
  \repeat volta 2 {
    f4 |
    f8[ g] a4  d,8[ e] f4 |
    f(  e) f a |
    a a a  a8[ g] |
    f2.  
  }
  a4 |
  g  g8[ f] f4 bes |
  \barNumberCheck #10
  bes(  a8[  g)] a4  a |
   a8[ g] a4  g8[ fis] g4 |
  fis2.  g4 |
  g c c c |
  c(  b) c   f,8[ e] |
  \barNumberCheck #15
   d8[ e] f4 f e |
  f2.  \bar "|."
}

tenor = \relative c' {
  \repeat volta 2 {
    d4 |
    d8[ e] f4 g c, |
    d(  c) c e |
    e d d cis |
    a2. 
  }
  [d8 c!] |
  bes4 c c  bes8[ c] |
  \barNumberCheck #10
  d4(  c8[  bes)] c4  f8[ es] |
  d4 d d d |
  d2.  d4 |
   c8[ d] e4 f g |
  a(  g) g c, |
  \barNumberCheck #15
  bes c  c8[( bes16  a)]  g8[ c] |
  c2.  \bar "|."
}

bass = \relative c {
  \voiceTwo
  \repeat volta 2 {
     d'8[ c] |
     bes4 a g f |
     bes,(  c) f\fermata cis |
     d8[ e]  f[ g] a4 a, |
     d2.\fermata 
  }
  d4 |
  g a  bes8[ a] g4 |
  \barNumberCheck #10
  f2 f4\fermata f |
  bes fis g g, |
  d'2.\fermata  b4 |
  c  c'8[ b] a4 g |
  f(  g) c,\fermata  f |
  \barNumberCheck #15
  g  a8[ bes] c4 c, |
  f2.\fermata \bar "|."
}

words = \lyricmode {
  \repeat volta 2 {
    Lord, be the light that guides our way
  }
  Lead us in peace through night and day.
}

\score {
  \new ChoirStaff <<
    \new Staff = "S" \with {
      instrumentName = "S"
      shortInstrumentName = "S"
    } {
      \clef treble
      \global
      \new Voice = "soprano" { \soprano }
    }

    \new Staff = "A" \with {
      instrumentName = "A"
      shortInstrumentName = "A"
    } {
      \clef treble
      \global
      \new Voice = "alto" { \alto }
    }

    \new Staff = "T" \with {
      instrumentName = "T"
      shortInstrumentName = "T"
    } {
      \clef "treble_8"
      \global
      \new Voice = "tenor" { \tenor }
    }

    \new Staff = "B" \with {
      instrumentName = "B"
      shortInstrumentName = "B"
    } {
      \clef bass
      \global
      \new Voice = "bass" { \bass }
    }

    \new Lyrics \lyricsto "soprano" { \words }
  >>

  \layout { }
  \midi { }
}
