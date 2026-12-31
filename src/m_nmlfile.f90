!=======================================================================
! 設定ファイル(namelist)を開く入口(developer.md §4.8)
!   list_* と、namelist を自分で読む物理モジュールは、open を直接書かずに
!   ここを通す。理由は 3 つ:
!   1. 書いたのに読まれないもの(§276)。namelist の読みは、探しているグループに
!      着くまでの文字を黙って読み飛ばすので、グループの名前のつづり違いや、終わりの
!      / の書き忘れは、「グループが書かれていない」のと見分けられない。読む前に
!      ファイル全体を調べて、行の番号を示して止まる(check_groups)
!   2. 書いてあるのに「グループが書かれていない」と同じになる読み(§274.1・§276)。
!      gfortran は、ファイルの最後が改行で終わらないときと、最後のグループの中に
!      余分な語(引用符のないファイル名など)があるときに、グループが見つから
!      ないときと同じ -1(End of file)を iostat に返す。任意のグループを読む側は
!      これを「書かれていない」とみなすので、書いた設定が黙って無視される。
!      これを直した一時的な写し(scratch)を作って、それを読ませる(open_copy)。
!      元のファイルは変えない
!   3. 開けないときのメッセージ。どの読み手も同じ 1 行の ERROR で止まる
!   設定ファイルは全ランクが冗長に読むので、判定は全ランクで同じ(par_stop)
!=======================================================================
module m_nmlfile
  use m_parallel, only : par_stop, par_warn, is_root
  use m_util, only : itoa
  implicit none
  private

  public :: nmlfile_open

  ! 設定ファイルに書けるグループと、そのファイルを指す &list_sysparam の変数(空欄は、fn_* を書かなくても読む
  ! もの)。グループを足したら、ここに 1 行足す。足さないと、そのグループを書いた設定ファイルが「ない名前」で
  ! 止まる。read(…, nml=…) で読む名前と合っていることは、tools/consistency/check.py の nmlfile が CI で調べる
  type :: t_group
    character(len=24) :: name
    character(len=16) :: key
  end type
  type(t_group), parameter :: groups(*) = [ &
    t_group("list_sysparam", ""), &
    t_group("list_geoinfo", ""), &
    t_group("list_nest", ""), &               ! 子の格子の設定ファイルから、親の計算が読む
    t_group("list_initial", "fn_initial"), &
    t_group("list_enc", "fn_enc"), &
    t_group("list_bound_edge", "fn_boundary"), &
    t_group("list_bound_source", "fn_boundary"), &
    t_group("list_bound_stage", "fn_boundary"), &
    t_group("list_bound_inflow", "fn_boundary"), &
    t_group("list_struct_pump", "fn_structure"), &
    t_group("list_struct_culvert", "fn_structure"), &
    t_group("list_struct_diversion", "fn_structure"), &
    t_group("list_struct_dam", "fn_structure"), &
    t_group("list_channel", "fn_channel"), &
    t_group("list_channel_breach", "fn_channel"), &
    t_group("list_tide", "fn_tide"), &
    t_group("list_wavefield", "fn_wavefield"), &
    t_group("list_wave", "fn_wave"), &
    t_group("list_precip", "fn_precip"), &
    t_group("list_intercept", "fn_intercept"), &
    t_group("list_intercept_fixed", "fn_intercept"), &
    t_group("list_intercept_initloss", "fn_intercept"), &
    t_group("list_meteo", "fn_meteo"), &
    t_group("list_evap", "fn_evap"), &
    t_group("list_snow", "fn_snow"), &
    t_group("list_glacier", "fn_glacier"), &
    t_group("list_lavaflow", "fn_lavaflow"), &
    t_group("list_bedmotion", "fn_bedmotion"), &
    t_group("list_gwflow", "fn_gwflow"), &
    t_group("list_gwflow_bucket", "fn_gwflow"), &
    t_group("list_gwflow_greenampt", "fn_gwflow"), &
    t_group("list_gwflow_lateral", "fn_gwflow"), &
    t_group("list_gwflow_layer2", "fn_gwflow"), &
    t_group("list_gwflow_conduit", "fn_gwflow"), &
    t_group("list_gwflow_pump", "fn_gwflow"), &
    t_group("list_gwflow_frost", "fn_gwflow"), &
    t_group("list_gwflow_bed", "fn_gwflow"), &
    t_group("list_gwflow_wall", "fn_gwflow"), &
    t_group("list_salt", "fn_salt"), &
    t_group("list_geomorph", "fn_geomorph"), &
    t_group("list_vegloss", "fn_vegloss"), &
    t_group("list_driftwood", "fn_driftwood"), &
    t_group("list_bldgdebris", "fn_bldgdebris"), &
    t_group("list_drifters", "fn_drifters"), &
    t_group("list_wq", "fn_wq"), &
    t_group("list_swi", "fn_swi"), &
    t_group("list_vz", "fn_vz"), &
    t_group("list_vz_column", "fn_vz"), &
    t_group("list_vz_zone", "fn_vz"), &
    t_group("list_sfm", "fn_sfm"), &
    t_group("list_sfm_zone", "fn_sfm"), &
    t_group("list_paddy", "fn_paddy"), &
    t_group("list_record", "fn_record"), &
    t_group("list_fault2disp", ""), &         ! utils/fault2disp の設定ファイル
    t_group("out2vtk", ""), &                 ! utils/out2vtk の設定ファイル
    t_group("list_boundary", "fn_boundary"), &      ! 前の版の名前。list_boundary が移行先を示して止まる
    t_group("list_bound_pump", "fn_boundary")]      ! 同上

  character(len=1), parameter :: lf = achar(10), cr = achar(13), tab = achar(9)
  character(len=*), parameter :: blank = " "//tab//cr//lf//","       ! 値の区切り。グループの中が、これだけなら中身なし
  character(len=*), parameter :: letters = "abcdefghijklmnopqrstuvwxyz"
  character(len=*), parameter :: name_chars = letters//"0123456789_"
  character(len=*), parameter :: wide_slash = char(239)//char(188)//char(143)     ! 全角の /(UTF-8)
  character(len=*), parameter :: bom = char(239)//char(187)//char(191)            ! ファイルの先頭の目印(UTF-8 の BOM)

contains

!----------------------------------------------------------------------
! 設定ファイル fname を開き、読むための装置番号 un を返す(先頭に位置づけて
! ある。閉じるのは呼び出し側。写しの scratch は、閉じれば消える)。
!   group: 読む namelist のグループ名(エラーの本文の先頭に付ける)
!----------------------------------------------------------------------
subroutine nmlfile_open(un, fname, group)
  integer, intent(out) :: un
  character(len=*), intent(in) :: fname
  character(len=*), intent(in) :: group
  character(len=:), allocatable :: s         ! ファイルの中身
  character(len=512) :: iom
  integer :: n, ios
  logical :: ex

  inquire(file=trim(fname), exist=ex)
  if (.not. ex) call par_stop(group//": cannot open "//trim(fname)//": no such file")

  open(newunit=un, file=trim(fname), status='old', action='read', access='stream', form='unformatted', &
       iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop(group//": cannot open "//trim(fname)//": "//trim(iom))
  inquire(unit=un, size=n)
  if (n > 0) then
    allocate(character(len=n) :: s)
    read(un, pos=1, iostat=ios, iomsg=iom) s
    if (ios /= 0) call par_stop(group//": cannot read "//trim(fname)//": "//trim(iom))
    close(un)
    call check_groups(s, trim(fname), group)
    call open_copy(un, s, ios, iom)
    if (ios == 0) return
    if (s(n:n) /= lf) then
      call par_stop(group//": the last line of "//trim(fname)//" does not end with a line break (press Enter " &
                    //"at the end of the file); a temporary copy could not be made: "//trim(iom))
    end if
  else
    close(un)
  end if

  ! 元のファイルをそのまま読む(空か、大きさが分からないか、写しを作れないとき)
  open(newunit=un, file=trim(fname), status='old', action='read', iostat=ios, iomsg=iom)
  if (ios /= 0) call par_stop(group//": cannot open "//trim(fname)//": "//trim(iom))
end subroutine


!----------------------------------------------------------------------
! 設定ファイルの中身 s を scratch に写し、先頭に位置づけて、その装置番号 un を返す
! (作れなければ ios /= 0)。写しは、次の 3 つだけを元のファイルから変える
!   - 先頭の目印(BOM)を除く。flang は、これが付いた行のグループを見つけない
!   - 最後の行も改行で終わらせる(§274.1)
!   - 最後に「 .」の行を足す。gfortran は、変数の名前でない語に出会うと、空白か = が
!     出てくるまで読み進めてから、その語を示すエラーにする。最後のグループでは、
!     その前にファイルの終わりに着いてしまうので、必ず空白に出会うようにする。
!     = でなくピリオドを書くのは、= のない変数の名前も、エラーにするため
!----------------------------------------------------------------------
subroutine open_copy(un, s, ios, iom)
  integer, intent(out) :: un
  character(len=*), intent(in) :: s
  integer, intent(out) :: ios
  character(len=*), intent(inout) :: iom
  integer :: i, k

  open(newunit=un, status='scratch', action='readwrite', iostat=ios, iomsg=iom)
  if (ios /= 0) return
  i = merge(len(bom) + 1, 1, index(s, bom) == 1)
  do while (ios == 0 .and. i <= len(s))
    k = index(s(i:), lf)
    if (k == 0) k = len(s) - i + 2           ! 改行で終わらない最後の行
    write(un, '(a)', iostat=ios, iomsg=iom) s(i:i+k-2)
    i = i + k
  end do
  if (ios == 0) write(un, '(a)', iostat=ios, iomsg=iom) " ."
  if (ios == 0) rewind(un, iostat=ios, iomsg=iom)
  if (ios /= 0) close(un)
end subroutine


!----------------------------------------------------------------------
! 設定ファイルの中身 s に、書いたのに読まれないものがあれば、行の番号を示して止まる(§276)
!   1. ない名前のグループ(つづり違い)・名前の直後の余分な文字(全角の空白など)
!   2. 終わりの / がないグループ・閉じていない引用符
!   3. / で読みが終わった後の値(1/10)・グループの外の設定・& の抜けた名前
!   4. 同じグループの 2 つ目(読まれるのは、先に書いた 1 つだけ)
! 説明(! から行の終わりまで)・中身のないグループ・使わない控えのグループ(is_spare)・グループの外の = を含まない
! 文は、そのまま通す。
! &list_sysparam を読むときは、対応する fn_* が書かれていないグループを、止めずに知らせる。fn_* を
! 書かないのは、機能を切る書きかたでもあるため(fn_* = '' と書いてあれば、知らせない)
!----------------------------------------------------------------------
subroutine check_groups(s, fname, group)
  character(len=*), intent(in) :: s
  character(len=*), intent(in) :: fname
  character(len=*), intent(in) :: group      ! エラーの本文の先頭に付ける名前
  character(len=:), allocatable :: t         ! s の写し(位置は s と同じ)。小文字にして、説明と引用符の中を消す
  character(len=:), allocatable :: name      ! いま調べているグループの名前
  character(len=:), allocatable :: keys      ! &list_sysparam の中身
  integer :: first(1:size(groups))           ! 表のグループの、1 つ目の & の位置(0 = ない)
  logical :: used(1:size(groups))            ! その 1 つ目に、中身があるか
  logical :: closed, filled
  integer :: i, j, k, e, m, n

  t = s//lf//"   "                           ! 最後の行も改行で終わらせる。余分な空白は、3 文字先まで見るため
  n = len(s) + 1
  call wipe()

  first = 0
  used = .false.
  keys = ""
  name = ""
  e = 0
  i = 1                                      ! 調べ終えた所の次の位置
  do
    j = next_group(i)                        ! 次のグループの & の位置
    call check_outside(i, j - 1)
    if (j > n) exit
    if (scan(t(max(j-1,1):j-1), "&$") > 0) then
      call par_stop(group//": "//at(j)//": put only one & in front of the group name")
    end if

    k = j                                    ! 名前の最後の文字の位置(区切りか、半角でない文字の手前まで)
    do while (is_graph(t(k+1:k+1)) .and. scan(t(k+1:k+1), '/&$,;"') == 0)
      k = k + 1
    end do
    name = t(j+1:k)
    e = k + scan(t(k+1:n), "/&$")            ! 終わりの / か、次の & の位置
    if (e == k) e = n
    closed = t(e:e) == "/" .or. (e < n .and. t(e+1:e+3) == "end")
    filled = verify(t(k+1:e-1), blank) > 0

    m = index_of(name)
    if (m == 0 .and. filled .and. .not. is_spare(name)) then
      call par_stop(group//": "//at(j)//": there is no group named &"//name//suggestion(name))
    end if
    if (scan(t(k+1:k+1), blank//'/&$;"') == 0) then
      call par_stop(group//": "//at(j)//": put a half-width space or a line break right after &"//name)
    end if
    if (.not. closed) then
      call par_stop(group//": &"//name//" ("//at(j)//") has no / at its end"//wide_note(k + 1, e))
    end if
    if (t(e:e) == "/" .and. filled) call check_slash()
    if (m > 0) then
      if (first(m) == 0) then
        first(m) = j
        used(m) = filled
        if (name == "list_sysparam") keys = t(k+1:e)
      else if (filled) then
        call par_stop(group//": &"//name//" is written twice in "//fname//" (lines "//itoa(line_of(first(m))) &
                      //" and "//itoa(line_of(j))//"), and only the first one is read")
      end if
    end if
    i = merge(e + 1, e + 4, t(e:e) == "/")   ! / か &end の次
  end do

  if (group /= "list_sysparam" .or. len(keys) == 0 .or. .not. is_root) return
  do m = 1, size(groups)
    if (.not. used(m) .or. len_trim(groups(m)%key) == 0) cycle
    if (has_word(keys, trim(groups(m)%key))) cycle
    call par_warn(group//": &"//trim(groups(m)%name)//" ("//at(first(m))//") is not read, because " &
                  //trim(groups(m)%key)//" is not written in &list_sysparam")
  end do

contains

  !--- t を小文字にして、説明を空白に、グループの中の引用符とその中身を " に替える(位置は変えない)
  subroutine wipe()
    logical :: inside                        ! グループの中か(外の ' は、ただの文字)
    integer :: i, k

    do i = 1, n
      if (t(i:i) >= "A" .and. t(i:i) <= "Z") t(i:i) = achar(iachar(t(i:i)) + 32)
    end do
    inside = .false.
    i = 1
    do while (i <= n)
      k = i
      if (t(i:i) == "!") then
        k = i + index(t(i:), lf) - 2
        t(i:k) = " "
      else if (inside .and. scan(t(i:i), "'""") > 0) then
        k = i + scan(t(i+1:), t(i:i)//lf)
        if (t(k:k) == lf) call par_stop(group//": "//at(i)//": the quotation mark is not closed")
        t(i:k) = repeat('"', k - i + 1)
      else if (t(i:i) == "/") then
        inside = .false.
      else if (scan(t(i:i), "&$") > 0) then
        inside = scan(t(i+1:i+1), letters) > 0 .and. t(i+1:i+3) /= "end"
      end if
      i = k + 1
    end do
  end subroutine

  !--- i 文字目から後ろで、次のグループの始まり(& と英字)の位置。なければ n + 1。&end は飛ばす
  integer function next_group(i)
    integer, intent(in) :: i
    integer :: k
    next_group = i - 1
    do
      k = scan(t(next_group+1:n), "&$")
      next_group = merge(next_group + k, n + 1, k > 0)
      if (k == 0) return
      if (scan(t(next_group+1:next_group+1), letters) > 0 .and. t(next_group+1:next_group+3) /= "end") return
    end do
  end function

  !--- グループの外の i1〜i2 文字目に、設定(名前 =)か、& の抜けたグループの名前があれば止まる
  subroutine check_outside(i1, i2)
    integer, intent(in) :: i1, i2
    integer :: a, b, k, p
    a = i1
    do while (a <= i2)
      b = min(i2, a + index(t(a:), lf) - 1)  ! この行の終わり
      k = scan(t(a:b), letters)
      if (k > 0) then
        if (index(t(a+k-1:b), "list_") == 1) then
          call par_stop(group//": "//at(a)//" is outside the groups and is not read: "//shown(a, b) &
                        //" (a group begins with a half-width & and its name, with no space between them)")
        end if
      end if
      k = index(t(a:b), "=")
      p = verify(t(a:a+k-2), blank, back=.true.)             ! = の前の文字
      if (p > 0) then
        if (scan(t(a+p-1:a+p-1), name_chars//")") > 0 .and. t(a+k:a+k) /= "=") then
          call par_stop(group//": "//at(a)//" is outside the groups and is not read: "//shown(a, b) &
                        //" (write it "//place()//", or begin it with ! if it is a comment)")
        end if
      end if
      a = b + 1
    end do
  end subroutine

  !--- グループの外の設定を、どこに書けばよいか(直前のグループの中)
  function place() result(text)
    character(len=:), allocatable :: text
    text = "in a group"
    if (e > 0) text = "before the end of &"//name//" in line "//itoa(line_of(e))
  end function

  !--- グループを終わらせた e 文字目の / が、値の途中(1/10、引用符のない 2020/01/01 や dir/a.txt)か、2 つ
  !    続きなら止まる。同じ行の、/ の前にも後ろにも何か書いてあるときだけ。/ の後ろに空白を置いた文は通す
  subroutine check_slash()
    integer :: a, b, k
    a = index(t(:e-1), lf, back=.true.) + 1                  ! この行の始まりと終わり
    b = e + index(t(e+1:), lf)
    if (verify(t(a:e-1), blank) == 0) return
    k = e + verify(t(e+1:b), " "//tab//cr//",")              ! / の次の文字(なければ、行の終わりの改行)
    if (.not. is_graph(t(k:k)) .or. scan(t(k:k), "&$") > 0) return
    if (k > e + 1 .and. scan(t(k:k), "/0123456789") == 0) return
    call par_stop(group//": "//at(e)//": a / outside quotation marks ends the group, so the rest is not read: " &
                  //shown(a, b)//" (write 0.1 for 1/10, and put file names and dates in quotation marks)")
  end subroutine

  !--- a〜b 文字目に全角の / があれば、それを示す文
  function wide_note(a, b) result(msg)
    integer, intent(in) :: a, b
    character(len=:), allocatable :: msg
    integer :: k
    msg = ""
    k = index(t(a:b), wide_slash)
    if (k > 0) msg = "; the / in line "//itoa(line_of(a + k - 1))//" is a full-width character"
  end function

  !--- a〜b 文字目の、説明と前後の空白を除いた元の文。長ければ 60 文字ほどで切る(UTF-8 の文字の途中では切らない)
  function shown(a, b) result(text)
    integer, intent(in) :: a, b
    character(len=:), allocatable :: text
    integer :: i1, i2, k
    i1 = a + verify(t(a:b), blank) - 1
    i2 = min(a + verify(t(a:b), blank, back=.true.) - 1, len(s))
    text = s(i1:i2)
    if (len(text) <= 60) return
    k = 60
    do while (k > 57 .and. iand(iachar(text(k+1:k+1)), 192) == 128)
      k = k - 1
    end do
    text = text(:k)//" ..."
  end function

  !--- i 文字目の場所("line 12 of param.txt")と、その行の番号
  function at(i) result(text)
    integer, intent(in) :: i
    character(len=:), allocatable :: text
    text = "line "//itoa(line_of(i))//" of "//fname
  end function

  integer function line_of(i)
    integer, intent(in) :: i
    integer :: k
    line_of = 1
    do k = 1, i - 1
      if (s(k:k) == lf) line_of = line_of + 1
    end do
  end function

end subroutine


!----------------------------------------------------------------------
! 半角の、空白でない文字か
!----------------------------------------------------------------------
pure logical function is_graph(c)
  character(len=1), intent(in) :: c
  is_graph = iachar(c) > 32 .and. iachar(c) < 127
end function


!----------------------------------------------------------------------
! 名前の表の番号(なければ、繰り返しを終えた 0)
!----------------------------------------------------------------------
pure integer function index_of(name)
  character(len=*), intent(in) :: name
  do index_of = size(groups), 1, -1
    if (groups(index_of)%name == name) return
  end do
end function


!----------------------------------------------------------------------
! 使わない控えのグループか(表にある名前の後ろに、_ と数字を付けたもの)。examples/List_samples/list_precip.txt が、
! &list_precip_1・&list_precip_2 … と例を並べて、使うものだけを &list_precip に直すように案内している
!----------------------------------------------------------------------
pure logical function is_spare(name)
  character(len=*), intent(in) :: name
  integer :: k
  k = index(name, "_", back=.true.)
  is_spare = k < len(name) .and. verify(name(k+1:), "0123456789") == 0
  if (is_spare) is_spare = index_of(name(:k-1)) > 0
end function


!----------------------------------------------------------------------
! t に語 w があるか(前後が、名前に使える文字でないもの。t の両端は、名前の文字でない)
!----------------------------------------------------------------------
pure logical function has_word(t, w)
  character(len=*), intent(in) :: t
  character(len=*), intent(in) :: w
  integer :: i, k
  has_word = .false.
  i = 1
  do while (.not. has_word)
    k = index(t(i+1:), w)
    if (k == 0) return
    i = i + k
    has_word = scan(t(i-1:i-1)//t(i+len(w):i+len(w)), name_chars) == 0
  end do
end function


!----------------------------------------------------------------------
! ない名前 name の、つづり違いとみられるグループを示す文。直す手数がいちばん少ないものを選ぶ。
! 短い名前ほど、少ない手数だけを近いとみなす(list_ の後ろが 4 文字まで 1、8 文字まで 2、それより長ければ 3)
!----------------------------------------------------------------------
function suggestion(name) result(msg)
  character(len=*), intent(in) :: name
  character(len=:), allocatable :: msg
  integer :: k, d, best

  msg = " (see examples/List_samples for the names)"
  if (len(name) > 40) return
  best = min(3, 1 + (len(name) - 6) / 4) + 1
  do k = 1, size(groups)
    d = edits(name, trim(groups(k)%name))
    if (d < best) then
      best = d
      msg = " (did you mean &"//trim(groups(k)%name)//"?)"
    end if
  end do
end function


!----------------------------------------------------------------------
! a を b に直す手数(1 文字の追加・削除・置き換え・隣との入れ替えの回数)
!----------------------------------------------------------------------
pure integer function edits(a, b)
  character(len=*), intent(in) :: a
  character(len=*), intent(in) :: b
  integer :: d(-1:len(a),-1:len(b))          ! d(i,j): a の i 文字目までを b の j 文字目までに直す手数(-1 は使わない)
  integer :: i, j

  d(0:,0) = [(i, i = 0, len(a))]
  d(0,0:) = [(j, j = 0, len(b))]
  do j = 1, len(b)
    do i = 1, len(a)
      d(i,j) = min(d(i-1,j) + 1, d(i,j-1) + 1, d(i-1,j-1) + merge(0, 1, a(i:i) == b(j:j)))
      if (i > 1 .and. j > 1) then
        if (a(i:i) == b(j-1:j-1) .and. a(i-1:i-1) == b(j:j)) d(i,j) = min(d(i,j), d(i-2,j-2) + 1)
      end if
    end do
  end do
  edits = d(len(a),len(b))
end function

end module m_nmlfile
