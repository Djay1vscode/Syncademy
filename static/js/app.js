document.getElementById("menuButton")?.addEventListener("click",()=>{
  document.getElementById("sidebar").classList.add("open");
});
document.getElementById("sidebarClose")?.addEventListener("click",()=>{
  document.getElementById("sidebar").classList.remove("open");
});
document.querySelectorAll(".loading-button").forEach((button)=>{
  button.closest("form")?.addEventListener("submit",()=>{
    button.disabled=true;
    button.textContent="Saving...";
  });
});
document.querySelectorAll(".student-filter-form select").forEach((select)=>{
  select.addEventListener("change",()=>select.form.requestSubmit());
});
const titleColorInput=document.getElementById("id_title_color");
const titleColorPicker=document.getElementById("titleColorPicker");
const titleColorPalette=document.getElementById("titleColorPalette");
if(titleColorInput&&titleColorPicker&&titleColorPalette){
  const updateHexFromPicker=()=>{titleColorInput.value=titleColorPicker.value;};
  titleColorPicker.addEventListener("input",updateHexFromPicker);
  titleColorPicker.addEventListener("change",updateHexFromPicker);
  titleColorPalette.addEventListener("change",()=>{
    if(!titleColorPalette.value)return;
    titleColorInput.value=titleColorPalette.value;
    titleColorPicker.value=titleColorPalette.value;
  });
  const updatePickerFromHex=()=>{
    if(/^#[0-9a-fA-F]{6}$/.test(titleColorInput.value)){
      titleColorPicker.value=titleColorInput.value;
    }
  };
  titleColorInput.addEventListener("input",updatePickerFromHex);
  titleColorInput.addEventListener("change",updatePickerFromHex);
}
document.querySelectorAll(".class-badge").forEach((badge)=>{
  const tooltip=badge.querySelector(".schedule-tooltip");
  if(!tooltip)return;
  const positionTooltip=()=>{
    const badgeRect=badge.getBoundingClientRect();
    const tooltipRect=tooltip.getBoundingClientRect();
    const fitsRight=badgeRect.right+tooltipRect.width+8<=window.innerWidth;
    const left=fitsRight?badgeRect.right+8:Math.max(8,badgeRect.left-tooltipRect.width-8);
    const top=Math.max(8,Math.min(badgeRect.top,window.innerHeight-tooltipRect.height-8));
    tooltip.style.left=`${left}px`;
    tooltip.style.top=`${top}px`;
  };
  badge.addEventListener("mouseenter",positionTooltip);
  badge.addEventListener("focus",positionTooltip);
});
setTimeout(()=>{
  document.querySelectorAll(".toast-region .toast").forEach((toast)=>toast.remove());
},5000);
