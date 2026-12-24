export type Lang = 'ar' | 'en'
export const T: Record<Lang, Record<string, string>> = {
  ar: { brand: 'سهيل', navName: 'الحفر', navChoose: 'الألوان', navOrder: 'الطلب', h1: 'ساعة ترى قلبها من خلال نجمة', now: 'وهذا وقتك الآن', cue: 'انزل لترى ما بداخلها',
    cap1: 'اثنتا عشرة ساعة، ونجمة باثني عشر رأسًا.',
    cap2: 'على اسم سهيل، ثاني ألمع نجوم الليل. به عرف العرب طريقهم في البحر والصحراء، وبطلوعه عرفوا أن حرّ الصيف انكسر.',
    cap3: 'ثم يعود كل جزء إلى مكانه.', nameH: 'اكتب اسمًا يبقى', nameA: 'الاسم المحفور على ظهر الساعة', nameP: 'حرّك الضوء فوق المعدن لترى الحفر.', name0: 'ليلى', tick: 'اسمع دقّتها', tock: 'أوقف الصوت', lens: 'مرّر المؤشر فوق الساعة لترى التفاصيل.', lensT: 'المس الساعة لترى التفاصيل.',
    chooseH: 'اخترها كما تحب', dial: 'المينا', metal: 'العلبة', strap: 'السوار', buy: 'اطلب ساعتك', concept: 'سهيل علامة متخيّلة، والسعر للعرض فقط.',
    lapis: 'لازورد', nile: 'أخضر النيل', ivory: 'عاجي', black: 'أسود', steel: 'فولاذ', gold: 'مذهّب', tan: 'عسلي', brown: 'بني', sblack: 'أسود',
    doneH: 'هكذا سيصل الطلب', doneP: 'هذه صفحة عرض: لم يُرسل طلب ولم يُدفع شيء.', close: 'العودة إلى الساعة', engraved: 'الحفر', none: 'بلا حفر', price: 'السعر', cur: 'جنيه', sumOf: 'سهيل {dial}', sum2: 'علبة {metal} وسوار من الجلد {strap}.', s_lapis: 'بمينا لازوردية', s_nile: 'بمينا بلون النيل', s_ivory: 'بمينا عاجية', s_black: 'بمينا سوداء', s_steel: 'من الفولاذ', s_gold: 'مطلية بالذهب', s_tan: 'العسلي', s_brown: 'البني', s_sblack: 'الأسود', sum3: 'وعلى ظهرها: {name}.', title: 'سهيل، ساعة ترى قلبها من خلال نجمة',
    p_crystal: 'بلورة الياقوت', p_minute: 'العقارب', p_lattice: 'الشبكة النجمية', p_dial: 'المينا', p_bridge_barrel: 'الجسور', p_balance: 'الميزان', p_spring: 'النابض', p_mainplate: 'اللوح الأساسي', p_case: 'العلبة', lang: 'English' },
  en: { brand: 'Suhail', navName: 'Engraving', navChoose: 'Colours', navOrder: 'Order', h1: 'A watch that shows its heart through a star', now: 'And this is your time now,', cue: 'Scroll to see inside',
    cap1: 'Twelve hours, one twelve-pointed star.',
    cap2: 'Named after Suhail, the second brightest star in the night sky. Arab sailors and travellers found their way by it, and knew from its rising that the summer heat had broken.',
    cap3: 'Then every part goes back to its place.', nameH: 'Write a name that stays', nameA: 'Name engraved on the case back', nameP: 'Move the light across the metal to see the cut.', name0: 'Layla', tick: 'Hear it beat', tock: 'Stop the sound', lens: 'Move over the watch to see the detail.', lensT: 'Touch the watch to see the detail.',
    chooseH: 'Make it yours', dial: 'Dial', metal: 'Case', strap: 'Strap', buy: 'Order your watch', concept: 'Suhail is an imagined brand, and the price is only a sample.',
    lapis: 'Lapis', nile: 'Nile green', ivory: 'Ivory', black: 'Black', steel: 'Steel', gold: 'Gilt', tan: 'Honey', brown: 'Brown', sblack: 'Black',
    doneH: 'This is how the order would arrive', doneP: 'This is a showcase: no order was sent and nothing was paid.', close: 'Back to the watch', engraved: 'Engraving', none: 'None', price: 'Price', cur: 'EGP', sumOf: 'Suhail {dial}', sum2: '{metal} case, {strap} leather strap.', s_lapis: 'in lapis', s_nile: 'in Nile green', s_ivory: 'in ivory', s_black: 'in black', s_steel: 'Steel', s_gold: 'Gold-plated', s_tan: 'honey', s_brown: 'brown', s_sblack: 'black', sum3: 'On the back: {name}.', title: 'Suhail, a watch that shows its heart through a star',
    p_crystal: 'Sapphire crystal', p_minute: 'Hands', p_lattice: 'Star lattice', p_dial: 'Dial', p_bridge_barrel: 'Bridges', p_balance: 'Balance', p_spring: 'Mainspring', p_mainplate: 'Main plate', p_case: 'Case', lang: 'العربية' }
}
export const PRICE = { steel: 48500, gold: 74000 } as const
